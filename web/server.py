"""Starlette ASGI web server & WebSocket API for Havells DigiTap."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
import asyncio
import base64
import json
import os
import tempfile

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Mount, Route, WebSocketRoute
from starlette.staticfiles import StaticFiles
from starlette.websockets import WebSocket, WebSocketDisconnect

from digitap.backend import DigiTapBackend, REGION_TO_COUNTRY_CODE
from digitap.models import DEVICE_CATALOG, LIGHT_SCENE_PRESETS, SceneItem, SceneTask
from digitap.storage import ConfigStore, default_config_path

STATIC_DIR = Path(__file__).parent / "static"


def _resolve_config_store() -> ConfigStore:
    env_path = os.environ.get("DIGITAP_CONFIG_PATH")
    if env_path:
        return ConfigStore(Path(env_path))
    if os.environ.get("VERCEL") or os.environ.get("RENDER"):
        return ConfigStore(Path(tempfile.gettempdir()) / "digitap_web_config.json")
    try:
        p = default_config_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        return ConfigStore(p)
    except OSError:
        return ConfigStore(Path(tempfile.gettempdir()) / "digitap_web_config.json")


class _WebHub:
    """Manages active WebSocket clients and broadcasts backend state updates."""

    def __init__(self, backend: DigiTapBackend) -> None:
        self.backend = backend
        self.clients: set[WebSocket] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def serialize_state(self) -> dict[str, Any]:
        sess = self.backend.store.session
        return {
            "session": {
                "logged_in": sess.logged_in,
                "email": sess.email,
                "display_name": sess.display_name,
                "region": sess.region,
                "user_code": sess.user_code,
                "connection_mode": sess.connection_mode,
                "cloud_region": sess.cloud_region,
            },
            "settings": self.backend.store.settings.to_dict(),
            "devices": [
                {
                    **d.to_dict(),
                    "current_rgb": list(d.current_rgb()),
                    "status_summary": d.status_summary(),
                }
                for d in self.backend.store.devices
            ],
            "scenes": [s.to_dict() for s in self.backend.store.scenes],
            "catalog": DEVICE_CATALOG,
            "scene_presets": LIGHT_SCENE_PRESETS,
            "regions": list(REGION_TO_COUNTRY_CODE.keys()),
        }

    def schedule_broadcast(self) -> None:
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(self.broadcast(), self._loop)

    async def broadcast(self) -> None:
        if not self.clients:
            return
        payload = json.dumps({"type": "state", "data": self.serialize_state()})
        dead: list[WebSocket] = []
        for ws in list(self.clients):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)


def create_app(store: ConfigStore | None = None) -> Starlette:
    backend = DigiTapBackend(store or _resolve_config_store())
    if backend.store.session.logged_in:
        backend.restore_saved_connections()

    hub = _WebHub(backend)
    backend.add_listener(hub.schedule_broadcast)

    @asynccontextmanager
    async def lifespan(_app: Starlette):
        hub.set_loop(asyncio.get_running_loop())
        stop_event = asyncio.Event()

        async def _ticker() -> None:
            while not stop_event.is_set():
                try:
                    events = backend.tick_timers_and_automations()
                    if events:
                        await hub.broadcast()
                except Exception:
                    pass
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=1.0)
                except asyncio.TimeoutError:
                    pass

        task = asyncio.create_task(_ticker())
        try:
            yield
        finally:
            stop_event.set()
            task.cancel()

    async def index(_request: Request) -> Response:
        return FileResponse(STATIC_DIR / "index.html")

    async def health(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok", "app": "Havells DigiTap Web"})

    async def get_state(_request: Request) -> JSONResponse:
        return JSONResponse(hub.serialize_state())

    async def login_email(request: Request) -> JSONResponse:
        body = await request.json()
        ok, msg = backend.login_with_email(
            email=str(body.get("email", "")),
            region=str(body.get("region", "India")),
            user_code=str(body.get("user_code", "")),
            mode=str(body.get("mode", backend.store.session.connection_mode or "demo")),
        )
        return JSONResponse({"ok": ok, "message": msg, "state": hub.serialize_state()}, status_code=200 if ok else 400)

    async def logout(_request: Request) -> JSONResponse:
        backend.logout()
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def qr_start(request: Request) -> JSONResponse:
        body = await request.json()
        user_code = str(body.get("user_code", "")).strip()
        ok, token, png_bytes, err = await asyncio.to_thread(backend.start_qr_login, user_code)
        if not ok:
            return JSONResponse({"ok": False, "error": err}, status_code=400)
        b64 = base64.b64encode(png_bytes).decode("ascii")
        return JSONResponse({"ok": True, "qr_token": token, "qr_data_url": f"data:image/png;base64,{b64}"})

    async def qr_poll(request: Request) -> JSONResponse:
        body = await request.json()
        ok, msg = await asyncio.to_thread(
            backend.poll_qr_login,
            str(body.get("qr_token", "")),
            str(body.get("user_code", "")),
        )
        return JSONResponse({"ok": ok, "message": msg, "state": hub.serialize_state()})

    async def cloud_connect(request: Request) -> JSONResponse:
        body = await request.json()
        ok, msg = await asyncio.to_thread(
            backend.connect_tuya_cloud,
            str(body.get("region", "India")),
            str(body.get("access_id", "")),
            str(body.get("access_secret", "")),
        )
        return JSONResponse({"ok": ok, "message": msg, "state": hub.serialize_state()}, status_code=200 if ok else 400)

    async def sync_devices(_request: Request) -> JSONResponse:
        if backend._sharing_manager is not None:
            await asyncio.to_thread(backend.sync_sharing_devices)
        elif backend._tuya_cloud is not None:
            s = backend.store.session
            await asyncio.to_thread(backend.connect_tuya_cloud, s.cloud_region, s.cloud_access_id, s.cloud_access_secret)
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def scan_lan(_request: Request) -> JSONResponse:
        results = await asyncio.to_thread(backend.scan_local_network)
        return JSONResponse({"ok": True, "devices": results})

    async def add_device(request: Request) -> JSONResponse:
        body = await request.json()
        dev = backend.add_device(
            name=str(body.get("name", "Havells Smart Light")),
            room=str(body.get("room", "Bedroom")),
            brand=str(body.get("brand", "Havells")),
            model=str(body.get("model", "Smart LED Bulb 9W RGB+CCT")),
            category=str(body.get("category", "dj")),
            device_id=str(body.get("device_id", "")),
            ip=str(body.get("ip", "")),
            local_key=str(body.get("local_key", "")),
            protocol_version=str(body.get("protocol_version", "3.3")),
        )
        return JSONResponse({"ok": True, "device": dev.to_dict(), "state": hub.serialize_state()})

    async def delete_device(request: Request) -> JSONResponse:
        dev_id = request.path_params["device_id"]
        backend.remove_device(dev_id)
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def update_device_meta(request: Request) -> JSONResponse:
        dev_id = request.path_params["device_id"]
        body = await request.json()
        if "name" in body:
            backend.rename_device(dev_id, str(body["name"]))
        if any(k in body for k in ("ip", "local_key", "protocol_version")):
            dev = backend.get_device(dev_id)
            if dev:
                backend.update_device_network(
                    dev_id,
                    str(body.get("ip", dev.ip)),
                    str(body.get("local_key", dev.local_key)),
                    str(body.get("protocol_version", dev.protocol_version)),
                )
        if "online" in body:
            backend.set_device_online(dev_id, bool(body["online"]))
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def control_device(request: Request) -> JSONResponse:
        dev_id = request.path_params["device_id"]
        body = await request.json()
        action = body.get("action")
        ok = False
        if action == "power":
            ok = await asyncio.to_thread(backend.set_power, dev_id, bool(body.get("power", True)))
        elif action == "white":
            ok = await asyncio.to_thread(
                backend.set_white,
                dev_id,
                int(body.get("brightness", 84)),
                int(body.get("color_temp", 94)),
            )
        elif action == "color":
            ok = await asyncio.to_thread(
                backend.set_color,
                dev_id,
                float(body.get("hue", 0)),
                float(body.get("saturation", 100)),
                int(body.get("brightness", 100)),
            )
        elif action == "brightness":
            ok = await asyncio.to_thread(backend.set_brightness, dev_id, int(body.get("brightness", 80)))
        elif action == "preset":
            preset = body.get("preset", {})
            ok = await asyncio.to_thread(backend.apply_scene_preset, dev_id, preset)
        elif action == "timer":
            ok = await asyncio.to_thread(backend.set_timer, dev_id, int(body.get("seconds", 0)))
        else:
            return JSONResponse({"ok": False, "error": f"Unknown action: {action}"}, status_code=400)
        return JSONResponse({"ok": ok, "state": hub.serialize_state()})

    async def save_preset(request: Request) -> JSONResponse:
        body = await request.json()
        mode = body.get("mode", "white")
        s = backend.store.settings
        if mode == "colour":
            s.color_presets.append([float(body.get("hue", 0)), float(body.get("saturation", 100))])
            s.color_presets = s.color_presets[-8:]
        else:
            s.white_presets.append(int(body.get("color_temp", 50)))
            s.white_presets = s.white_presets[-8:]
        backend.store.save()
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def create_scene(request: Request) -> JSONResponse:
        body = await request.json()
        tasks = [
            SceneTask(
                device_id=str(t["device_id"]),
                device_name=str(t.get("device_name", "Light")),
                power=bool(t.get("power", True)),
                mode=t.get("mode", "white"),
                brightness=int(t.get("brightness", 84)),
                color_temp=int(t.get("color_temp", 94)),
                hue=float(t.get("hue", 0)),
                saturation=float(t.get("saturation", 100)),
            )
            for t in body.get("tasks", [])
        ]
        sc = SceneItem(
            name=str(body.get("name", "New Scene")),
            kind=body.get("kind", "tap_to_run"),
            enabled=bool(body.get("enabled", True)),
            schedule_time=str(body.get("schedule_time", "18:30")),
            tasks=tasks,
        )
        backend.add_scene(sc)
        return JSONResponse({"ok": True, "scene": sc.to_dict(), "state": hub.serialize_state()})

    async def toggle_scene(request: Request) -> JSONResponse:
        sid = request.path_params["scene_id"]
        body = await request.json()
        backend.toggle_scene_enabled(sid, bool(body.get("enabled", True)))
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def run_scene(request: Request) -> JSONResponse:
        sid = request.path_params["scene_id"]
        count = await asyncio.to_thread(backend.run_scene, sid)
        return JSONResponse({"ok": True, "executed": count, "state": hub.serialize_state()})

    async def delete_scene(request: Request) -> JSONResponse:
        sid = request.path_params["scene_id"]
        backend.delete_scene(sid)
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def update_settings(request: Request) -> JSONResponse:
        body = await request.json()
        st = backend.store.settings
        if "touch_tone" in body:
            st.touch_tone = bool(body["touch_tone"])
        if "temperature_unit" in body and body["temperature_unit"] in ("C", "F"):
            st.temperature_unit = body["temperature_unit"]
        if "user_code" in body:
            backend.store.session.user_code = str(body["user_code"]).strip()
        backend.store.save()
        return JSONResponse({"ok": True, "state": hub.serialize_state()})

    async def diagnosis(_request: Request) -> JSONResponse:
        res = await asyncio.to_thread(backend.run_network_diagnosis)
        return JSONResponse({"ok": True, "diagnosis": res})

    async def clear_cache(_request: Request) -> JSONResponse:
        freed = backend.store.clear_cache()
        return JSONResponse({"ok": True, "freed_bytes": freed, "state": hub.serialize_state()})

    async def ws_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        hub.clients.add(websocket)
        try:
            await websocket.send_text(json.dumps({"type": "state", "data": hub.serialize_state()}))
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            hub.clients.discard(websocket)
        except Exception:
            hub.clients.discard(websocket)

    routes = [
        Route("/", index),
        Route("/health", health),
        Route("/api/state", get_state),
        Route("/api/auth/login", login_email, methods=["POST"]),
        Route("/api/auth/logout", logout, methods=["POST"]),
        Route("/api/auth/qr/start", qr_start, methods=["POST"]),
        Route("/api/auth/qr/poll", qr_poll, methods=["POST"]),
        Route("/api/auth/cloud", cloud_connect, methods=["POST"]),
        Route("/api/devices/sync", sync_devices, methods=["POST"]),
        Route("/api/devices/scan", scan_lan, methods=["POST"]),
        Route("/api/devices", add_device, methods=["POST"]),
        Route("/api/devices/{device_id}", update_device_meta, methods=["PATCH"]),
        Route("/api/devices/{device_id}", delete_device, methods=["DELETE"]),
        Route("/api/devices/{device_id}/control", control_device, methods=["POST"]),
        Route("/api/presets", save_preset, methods=["POST"]),
        Route("/api/scenes", create_scene, methods=["POST"]),
        Route("/api/scenes/{scene_id}", toggle_scene, methods=["PATCH"]),
        Route("/api/scenes/{scene_id}/run", run_scene, methods=["POST"]),
        Route("/api/scenes/{scene_id}", delete_scene, methods=["DELETE"]),
        Route("/api/settings", update_settings, methods=["PATCH"]),
        Route("/api/diagnosis", diagnosis),
        Route("/api/cache/clear", clear_cache, methods=["POST"]),
        WebSocketRoute("/ws", ws_endpoint),
        Mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static"),
    ]

    app = Starlette(routes=routes, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return app


app = create_app()
