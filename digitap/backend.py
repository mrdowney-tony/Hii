"""Unified Havells DigiTap Desktop backend: Tuya Sharing QR, Tuya Cloud, Local LAN, and Virtual/Demo."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any, Callable
import json
import socket
import uuid

import qrcode

from .models import (
    AccountSession,
    LightMode,
    SceneItem,
    SceneTask,
    SmartLight,
    clamp,
    format_tuya_colour_v2,
    hsv_to_rgb,
    parse_tuya_colour,
)
from .storage import ConfigStore, make_demo_devices, make_demo_scenes

try:
    import tinytuya
except Exception:  # pragma: no cover
    tinytuya = None

try:
    from tuya_sharing import (
        CustomerDevice,
        LoginControl,
        Manager,
        SharingDeviceListener,
        SharingTokenListener,
    )
except Exception:  # pragma: no cover
    CustomerDevice = Any
    LoginControl = None
    Manager = None
    SharingDeviceListener = object
    SharingTokenListener = object


REGION_TO_COUNTRY_CODE: dict[str, tuple[str, str]] = {
    "India": ("91", "in"),
    "United States": ("1", "us"),
    "Europe": ("44", "eu"),
    "China": ("86", "cn"),
}


class _TokenListener(SharingTokenListener):  # type: ignore[misc]
    def __init__(self, store: ConfigStore) -> None:
        self.store = store

    def update_token(self, token_info: dict[str, Any]) -> None:
        self.store.session.sharing_token_info = dict(token_info)
        self.store.save()


class _DeviceListener(SharingDeviceListener):  # type: ignore[misc]
    def __init__(self, backend: "DigiTapBackend") -> None:
        self.backend = backend

    def update_device(
        self,
        device: CustomerDevice,
        updated_status_properties: list[str] | None = None,
        dp_timestamps: dict | None = None,
    ) -> None:
        self.backend.ingest_sharing_device(device)
        self.backend.notify_change()

    def add_device(self, device: CustomerDevice) -> None:
        self.backend.ingest_sharing_device(device)
        self.backend.notify_change()

    def remove_device(self, device_id: str) -> None:
        self.backend.store.devices = [d for d in self.backend.store.devices if d.id != device_id]
        self.backend.store.save()
        self.backend.notify_change()


class DigiTapBackend:
    """Coordinates account sessions, device discovery, light controls, scenes, and timers."""

    def __init__(self, store: ConfigStore | None = None) -> None:
        self.store = store or ConfigStore()
        self._listeners: list[Callable[[], None]] = []
        self._sharing_manager: Any = None
        self._tuya_cloud: Any = None
        self._login_ctrl: Any = None
        self.last_error: str = ""

    # ------------------------------------------------------------------
    # Observer hooks
    # ------------------------------------------------------------------
    def add_listener(self, cb: Callable[[], None]) -> None:
        if cb not in self._listeners:
            self._listeners.append(cb)

    def remove_listener(self, cb: Callable[[], None]) -> None:
        if cb in self._listeners:
            self._listeners.remove(cb)

    def notify_change(self) -> None:
        for cb in list(self._listeners):
            try:
                cb()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Email Login & Session Management
    # ------------------------------------------------------------------
    def login_with_email(
        self,
        email: str,
        region: str = "India",
        user_code: str = "",
        mode: str = "demo",
    ) -> tuple[bool, str]:
        """Sign into the DigiTap Desktop profile using an email address."""
        cleaned = email.strip()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            return False, "Please enter a valid email address."

        cc, cloud_reg = REGION_TO_COUNTRY_CODE.get(region, ("91", "in"))
        sess = self.store.session
        sess.logged_in = True
        sess.email = cleaned
        if not sess.display_name:
            sess.display_name = cleaned.split("@")[0].replace(".", " ").title()
        sess.region = region
        sess.country_code = cc
        sess.cloud_region = cloud_reg
        if user_code.strip():
            sess.user_code = user_code.strip()
        if mode in ("demo", "tuya_sharing", "tuya_cloud", "local_lan"):
            sess.connection_mode = mode  # type: ignore[assignment]

        if not self.store.devices and sess.connection_mode == "demo":
            self.store.devices = make_demo_devices()
            self.store.scenes = make_demo_scenes()

        self.store.save()
        self.notify_change()
        return True, f"Signed in as {cleaned} ({region})"

    def logout(self) -> None:
        if self._sharing_manager is not None:
            try:
                if self._sharing_manager.mq is not None:
                    self._sharing_manager.mq.stop()
            except Exception:
                pass
            self._sharing_manager = None
        self._tuya_cloud = None
        self.store.session.logged_in = False
        self.store.session.sharing_token_info = {}
        self.store.session.sharing_terminal_id = ""
        self.store.save()
        self.notify_change()

    def restore_saved_connections(self) -> str:
        """Attempt to restore an existing Tuya Sharing or Cloud OpenAPI session."""
        sess = self.store.session
        if not sess.logged_in:
            return "Not signed in"

        if sess.connection_mode == "tuya_sharing" and sess.sharing_token_info and Manager is not None:
            try:
                self._sharing_manager = Manager(
                    sess.sharing_client_id,
                    sess.user_code,
                    sess.sharing_terminal_id,
                    sess.sharing_endpoint,
                    sess.sharing_token_info,
                    _TokenListener(self.store),
                )
                self._sharing_manager.add_device_listener(_DeviceListener(self))
                self.sync_sharing_devices()
                self._sharing_manager.refresh_mq()
                return "Connected via DigiTap / Tuya Account"
            except Exception as exc:
                self.last_error = str(exc)

        if sess.connection_mode == "tuya_cloud" and sess.cloud_access_id and sess.cloud_access_secret:
            ok, msg = self.connect_tuya_cloud(sess.cloud_region, sess.cloud_access_id, sess.cloud_access_secret)
            if ok:
                return msg

        return f"Active ({sess.connection_mode})"

    # ------------------------------------------------------------------
    # Path 1: DigiTap / Tuya Sharing QR Account Link
    # ------------------------------------------------------------------
    def start_qr_login(self, user_code: str) -> tuple[bool, str, bytes, str]:
        """Request a QR login token and return (ok, qr_token, png_bytes, error_msg)."""
        if LoginControl is None:
            return False, "", b"", "tuya-device-sharing-sdk is not installed."
        uc = user_code.strip()
        if not uc:
            return False, "", b"", "Enter your User Code from DigiTap -> Me -> Settings -> Account & Security -> User Code."

        try:
            self._login_ctrl = LoginControl()
            client_id = self.store.session.sharing_client_id or "HA_3y9q4ak7g4ephrvke"
            resp = self._login_ctrl.qr_code(client_id=client_id, schema="haauthorize", user_code=uc)
            if not resp.get("success"):
                msg = resp.get("msg") or str(resp)
                return False, "", b"", f"QR request failed: {msg}"
            qr_token = resp.get("result", {}).get("qrcode", "")
            if not qr_token:
                return False, "", b"", "No QR token returned by cloud server."
            qr_payload = f"tuyaSmart--qrLogin?token={qr_token}"
            img = qrcode.make(qr_payload)
            buf = BytesIO()
            img.save(buf, format="PNG")
            self.store.session.user_code = uc
            self.store.save()
            return True, qr_token, buf.getvalue(), ""
        except Exception as exc:
            return False, "", b"", f"Network error requesting QR code: {exc}"

    def poll_qr_login(self, qr_token: str, user_code: str) -> tuple[bool, str]:
        """Poll for QR authorization result and sync devices if authorized."""
        if self._login_ctrl is None or Manager is None:
            return False, "QR session not initialized."
        client_id = self.store.session.sharing_client_id or "HA_3y9q4ak7g4ephrvke"
        try:
            ok, info = self._login_ctrl.login_result(qr_token, client_id, user_code.strip())
            if not ok:
                return False, info.get("msg", "Waiting for QR scan...")

            sess = self.store.session
            sess.user_code = user_code.strip()
            sess.sharing_terminal_id = info.get("terminal_id", "")
            sess.sharing_endpoint = info.get("endpoint", "")
            sess.sharing_token_info = dict(info)
            if info.get("username") and not sess.email:
                sess.email = info["username"]
            sess.connection_mode = "tuya_sharing"
            sess.logged_in = True

            self._sharing_manager = Manager(
                client_id,
                sess.user_code,
                sess.sharing_terminal_id,
                sess.sharing_endpoint,
                sess.sharing_token_info,
                _TokenListener(self.store),
            )
            self._sharing_manager.add_device_listener(_DeviceListener(self))
            count = self.sync_sharing_devices()
            self._sharing_manager.refresh_mq()
            self.store.save()
            self.notify_change()
            return True, f"Linked! Synced {count} device(s) from your account."
        except Exception as exc:
            return False, f"QR verification error: {exc}"

    def sync_sharing_devices(self) -> int:
        """Pull all devices & scenes from tuya_sharing Manager into ConfigStore."""
        if self._sharing_manager is None:
            return 0
        self._sharing_manager.update_device_cache()
        synced: list[SmartLight] = []
        for dev in self._sharing_manager.device_map.values():
            synced.append(self._convert_sharing_device(dev))
        if synced:
            # Replace demo devices once real devices are synced, preserve manually added LAN ones
            lan_only = [d for d in self.store.devices if d.source == "local_lan" and d.id not in {s.id for s in synced}]
            self.store.devices = synced + lan_only
        try:
            cloud_scenes = self._sharing_manager.query_scenes()
            existing_by_cid = {s.cloud_scene_id: s for s in self.store.scenes if s.cloud_scene_id}
            for sc in cloud_scenes:
                sid = str(getattr(sc, "scene_id", ""))
                if sid and sid not in existing_by_cid:
                    self.store.scenes.append(
                        SceneItem(
                            id=f"cloud-{sid}",
                            name=getattr(sc, "name", "Cloud Scene"),
                            kind="tap_to_run",
                            enabled=bool(getattr(sc, "enabled", True)),
                            cloud_scene_id=sid,
                            cloud_home_id=str(getattr(sc, "home_id", "")),
                        )
                    )
        except Exception:
            pass
        self.store.save()
        self.notify_change()
        return len(synced)

    def ingest_sharing_device(self, dev: Any) -> SmartLight:
        light = self._convert_sharing_device(dev)
        for idx, existing in enumerate(self.store.devices):
            if existing.id == light.id:
                self.store.devices[idx] = light
                self.store.save()
                return light
        self.store.devices.append(light)
        self.store.save()
        return light

    def _convert_sharing_device(self, dev: Any) -> SmartLight:
        status = getattr(dev, "status", {}) or {}
        return self._build_light_from_dp_status(
            dev_id=str(getattr(dev, "id", "")),
            name=str(getattr(dev, "name", "Smart Light")),
            category=str(getattr(dev, "category", "dj")),
            product_name=str(getattr(dev, "product_name", "Havells Smart Light")),
            online=bool(getattr(dev, "online", True)),
            ip=str(getattr(dev, "ip", "")),
            local_key=str(getattr(dev, "local_key", "")),
            status=status,
            source="tuya_sharing",
        )

    # ------------------------------------------------------------------
    # Path 2: Tuya Cloud OpenAPI (tinytuya.Cloud)
    # ------------------------------------------------------------------
    def connect_tuya_cloud(
        self,
        region: str,
        access_id: str,
        access_secret: str,
    ) -> tuple[bool, str]:
        """Connect to Tuya IoT Cloud OpenAPI (Access ID + Secret) and import Havells devices + local keys."""
        if tinytuya is None:
            return False, "tinytuya is not installed."
        aid = access_id.strip()
        asec = access_secret.strip()
        if not aid or not asec:
            return False, "Access ID and Access Secret are required."

        reg_code = REGION_TO_COUNTRY_CODE.get(region, ("91", region.lower()))[1]
        if region.lower() in ("in", "us", "eu", "cn"):
            reg_code = region.lower()

        try:
            cloud = tinytuya.Cloud(apiRegion=reg_code, apiKey=aid, apiSecret=asec)
            devices_resp = cloud.getdevices(verbose=True)
            if isinstance(devices_resp, dict) and devices_resp.get("Error"):
                return False, f"Tuya Cloud error: {devices_resp.get('Error')}"
            raw_list = devices_resp.get("result", []) if isinstance(devices_resp, dict) else devices_resp
            if not isinstance(raw_list, list):
                return False, f"Unexpected response from Tuya Cloud: {devices_resp}"

            self._tuya_cloud = cloud
            sess = self.store.session
            sess.connection_mode = "tuya_cloud"
            sess.cloud_region = reg_code
            sess.cloud_access_id = aid
            sess.cloud_access_secret = asec
            sess.logged_in = True

            imported: list[SmartLight] = []
            for item in raw_list:
                dev_id = str(item.get("id", ""))
                status_map: dict[str, Any] = {}
                try:
                    st_resp = cloud.getstatus(dev_id)
                    for entry in st_resp.get("result", []) if isinstance(st_resp, dict) else []:
                        if "code" in entry:
                            status_map[entry["code"]] = entry.get("value")
                except Exception:
                    pass
                imported.append(
                    self._build_light_from_dp_status(
                        dev_id=dev_id,
                        name=str(item.get("name", "Havells Light")),
                        category=str(item.get("category", "dj")),
                        product_name=str(item.get("product_name", "Havells Smart Light")),
                        online=bool(item.get("online", True)),
                        ip=str(item.get("ip", "")),
                        local_key=str(item.get("local_key", "")),
                        status=status_map,
                        source="tuya_cloud",
                    )
                )

            if imported:
                self.store.devices = imported
            self.store.save()
            self.notify_change()
            return True, f"Connected to Tuya Cloud ({reg_code.upper()}). Imported {len(imported)} device(s)."
        except Exception as exc:
            return False, f"Cloud connection failed: {exc}"

    # ------------------------------------------------------------------
    # Path 3: Local Wi-Fi Scan & Direct LAN Control
    # ------------------------------------------------------------------
    def scan_local_network(self) -> list[dict[str, Any]]:
        """Scan local Wi-Fi subnet for Tuya/Havells smart devices using UDP broadcast."""
        if tinytuya is None:
            return []
        try:
            found = tinytuya.deviceScan(verbose=False, maxretry=2, poll=False)
            results: list[dict[str, Any]] = []
            if isinstance(found, dict):
                for ip, info in found.items():
                    if isinstance(info, dict):
                        results.append(
                            {
                                "ip": ip,
                                "id": info.get("gwId") or info.get("id") or "",
                                "version": str(info.get("version", "3.3")),
                                "productKey": info.get("productKey", ""),
                            }
                        )
            return results
        except Exception as exc:
            self.last_error = str(exc)
            return []

    def add_device(
        self,
        name: str,
        room: str = "Bedroom",
        brand: str = "Havells",
        model: str = "Smart LED Bulb 9W RGB+CCT",
        category: str = "dj",
        device_id: str = "",
        ip: str = "",
        local_key: str = "",
        protocol_version: str = "3.3",
    ) -> SmartLight:
        """Add either a real LAN smart light or a virtual/demo light."""
        is_lan = bool(device_id.strip() and (ip.strip() or local_key.strip()))
        dev_id = device_id.strip() or f"demo-{uuid.uuid4().hex[:8]}"

        for idx, existing in enumerate(self.store.devices):
            if existing.id == dev_id:
                existing.name = name.strip() or existing.name
                existing.room = room.strip() or existing.room
                if ip.strip():
                    existing.ip = ip.strip()
                if local_key.strip():
                    existing.local_key = local_key.strip()
                if is_lan:
                    existing.source = "local_lan"
                self.store.devices[idx] = existing
                self.store.save()
                self.notify_change()
                return existing

        light = SmartLight(
            id=dev_id,
            name=name.strip() or "Havells Smart Light",
            room=room.strip() or "Bedroom",
            brand=brand,
            model=model,
            category=category,
            online=True,
            power=True,
            mode="white",
            brightness=100,
            color_temp=75,
            source="local_lan" if is_lan else "demo",
            ip=ip.strip(),
            local_key=local_key.strip(),
            protocol_version=protocol_version or "3.3",
        )
        self.store.devices.append(light)
        self.store.save()
        self.notify_change()
        return light

    def remove_device(self, device_id: str) -> None:
        self.store.devices = [d for d in self.store.devices if d.id != device_id]
        self.store.save()
        self.notify_change()

    def rename_device(self, device_id: str, new_name: str) -> None:
        dev = self.get_device(device_id)
        if dev and new_name.strip():
            dev.name = new_name.strip()
            self.store.save()
            self.notify_change()

    def update_device_network(self, device_id: str, ip: str, local_key: str, version: str) -> None:
        dev = self.get_device(device_id)
        if dev:
            dev.ip = ip.strip()
            dev.local_key = local_key.strip()
            dev.protocol_version = version.strip() or "3.3"
            if dev.ip and dev.local_key and dev.source == "demo":
                dev.source = "local_lan"
            self.store.save()
            self.notify_change()

    def set_device_online(self, device_id: str, online: bool) -> None:
        dev = self.get_device(device_id)
        if dev:
            dev.online = online
            self.store.save()
            self.notify_change()

    def get_device(self, device_id: str) -> SmartLight | None:
        for d in self.store.devices:
            if d.id == device_id:
                return d
        return None

    # ------------------------------------------------------------------
    # Light Control Commands
    # ------------------------------------------------------------------
    def set_power(self, device_id: str, power: bool) -> bool:
        dev = self.get_device(device_id)
        if not dev:
            return False
        dev.power = bool(power)
        if dev.source == "demo" and not dev.online:
            dev.online = True
        self.store.save()
        self.notify_change()
        return self._dispatch_commands(dev, [{"code": self._dp(dev, "switch", "switch_led"), "value": dev.power}], action="power")

    def set_white(self, device_id: str, brightness: int, color_temp: int) -> bool:
        dev = self.get_device(device_id)
        if not dev:
            return False
        dev.power = True
        dev.mode = "white"
        dev.brightness = int(clamp(brightness, 1, 100))
        dev.color_temp = int(clamp(color_temp, 0, 100))
        dev.active_scene_name = ""
        self.store.save()
        self.notify_change()

        bright_dp = self._dp(dev, "bright", "bright_value_v2")
        temp_dp = self._dp(dev, "temp", "temp_value_v2")
        bright_val = int(round(dev.brightness * 10)) if "v2" in bright_dp else int(round(25 + (dev.brightness / 100.0) * 230))
        temp_val = int(round(dev.color_temp * 10)) if "v2" in temp_dp else int(round(dev.color_temp * 2.55))

        cmds = [
            {"code": self._dp(dev, "switch", "switch_led"), "value": True},
            {"code": "work_mode", "value": "white"},
            {"code": bright_dp, "value": bright_val},
            {"code": temp_dp, "value": temp_val},
        ]
        return self._dispatch_commands(dev, cmds, action="white")

    def set_color(self, device_id: str, hue: float, saturation: float, brightness: int) -> bool:
        dev = self.get_device(device_id)
        if not dev:
            return False
        dev.power = True
        dev.mode = "colour"
        dev.hue = round(hue % 360.0, 1)
        dev.saturation = round(clamp(saturation, 0.0, 100.0), 1)
        dev.brightness = int(clamp(brightness, 1, 100))
        dev.active_scene_name = ""
        self.store.save()
        self.notify_change()

        colour_dp = self._dp(dev, "colour", "colour_data_v2")
        cmds = [
            {"code": self._dp(dev, "switch", "switch_led"), "value": True},
            {"code": "work_mode", "value": "colour"},
            {"code": colour_dp, "value": format_tuya_colour_v2(dev.hue, dev.saturation, dev.brightness)},
        ]
        return self._dispatch_commands(dev, cmds, action="color")

    def set_brightness(self, device_id: str, brightness: int) -> bool:
        dev = self.get_device(device_id)
        if not dev:
            return False
        if dev.mode == "colour":
            return self.set_color(device_id, dev.hue, dev.saturation, brightness)
        return self.set_white(device_id, brightness, dev.color_temp)

    def apply_scene_preset(self, device_id: str, preset: dict[str, Any]) -> bool:
        dev = self.get_device(device_id)
        if not dev:
            return False
        dev.active_scene_name = str(preset.get("name", ""))
        if preset.get("mode") == "colour":
            ok = self.set_color(
                device_id,
                float(preset.get("hue", 0)),
                float(preset.get("sat", 100)),
                int(preset.get("brightness", 80)),
            )
        else:
            ok = self.set_white(
                device_id,
                int(preset.get("brightness", 80)),
                int(preset.get("color_temp", 50)),
            )
        dev.active_scene_name = str(preset.get("name", ""))
        self.store.save()
        self.notify_change()
        return ok

    def set_timer(self, device_id: str, seconds: int) -> bool:
        dev = self.get_device(device_id)
        if not dev:
            return False
        dev.timer_seconds = max(0, int(seconds))
        self.store.save()
        self.notify_change()
        return self._dispatch_commands(
            dev,
            [{"code": self._dp(dev, "countdown", "countdown_1"), "value": dev.timer_seconds}],
            action="timer",
        )

    def _dp(self, dev: SmartLight, key: str, default: str) -> str:
        return dev.dp_codes.get(key, default)

    def _dispatch_commands(self, dev: SmartLight, commands: list[dict[str, Any]], action: str) -> bool:
        """Send commands to Local LAN, Tuya Sharing Cloud, or Tuya OpenAPI; Demo returns True."""
        if dev.source == "demo":
            return True

        # Prefer fast local LAN control when ip + local_key are present
        if tinytuya is not None and dev.ip and dev.local_key:
            try:
                bulb = tinytuya.BulbDevice(dev.id, dev.ip, dev.local_key)
                bulb.set_version(float(dev.protocol_version or "3.3"))
                bulb.set_socketTimeout(2)
                if action == "power":
                    if dev.power:
                        bulb.turn_on(nowait=True)
                    else:
                        bulb.turn_off(nowait=True)
                    return True
                if action == "white":
                    bulb.set_white_percentage(dev.brightness, dev.color_temp, nowait=True)
                    return True
                if action == "color":
                    r, g, b = hsv_to_rgb(dev.hue, dev.saturation, dev.brightness)
                    bulb.set_colour(r, g, b, nowait=True)
                    return True
            except Exception as exc:
                self.last_error = f"Local LAN fallback to cloud: {exc}"

        if self._sharing_manager is not None and dev.source == "tuya_sharing":
            try:
                self._sharing_manager.send_commands(dev.id, commands)
                return True
            except Exception as exc:
                self.last_error = f"Tuya Sharing command error: {exc}"
                return False

        if self._tuya_cloud is not None and dev.source == "tuya_cloud":
            try:
                self._tuya_cloud.sendcommand(dev.id, {"commands": commands})
                return True
            except Exception as exc:
                self.last_error = f"Tuya Cloud command error: {exc}"
                return False

        return dev.source == "local_lan"

    # ------------------------------------------------------------------
    # Scenes, Automations & Timers
    # ------------------------------------------------------------------
    def add_scene(self, scene: SceneItem) -> None:
        self.store.scenes.append(scene)
        self.store.save()
        self.notify_change()

    def delete_scene(self, scene_id: str) -> None:
        self.store.scenes = [s for s in self.store.scenes if s.id != scene_id]
        self.store.save()
        self.notify_change()

    def toggle_scene_enabled(self, scene_id: str, enabled: bool) -> None:
        for s in self.store.scenes:
            if s.id == scene_id:
                s.enabled = enabled
                break
        self.store.save()
        self.notify_change()

    def run_scene(self, scene_id: str) -> int:
        """Execute all tasks inside a Tap-to-Run or Automation scene."""
        target = next((s for s in self.store.scenes if s.id == scene_id), None)
        if not target:
            return 0
        if target.cloud_scene_id and self._sharing_manager is not None:
            try:
                self._sharing_manager.trigger_scene(target.cloud_home_id, target.cloud_scene_id)
            except Exception as exc:
                self.last_error = str(exc)

        executed = 0
        for task in target.tasks:
            dev = self.get_device(task.device_id)
            if not dev:
                continue
            if not task.power:
                self.set_power(dev.id, False)
            elif task.mode == "colour":
                self.set_color(dev.id, task.hue, task.saturation, task.brightness)
            else:
                self.set_white(dev.id, task.brightness, task.color_temp)
            executed += 1
        return executed

    def tick_timers_and_automations(self, now: datetime | None = None) -> list[str]:
        """Advance countdown timers by 1s and trigger matching enabled Automations."""
        now = now or datetime.now()
        events: list[str] = []
        changed = False

        for dev in self.store.devices:
            if dev.timer_seconds > 0:
                dev.timer_seconds -= 1
                changed = True
                if dev.timer_seconds == 0:
                    new_state = not dev.power
                    self.set_power(dev.id, new_state)
                    events.append(f"Timer completed: {dev.name} turned {'ON' if new_state else 'OFF'}")

        minute_key = now.strftime("%Y-%m-%d %H:%M")
        hm = now.strftime("%H:%M")
        weekday = now.strftime("%a")

        for sc in self.store.scenes:
            if (
                sc.kind == "automation"
                and sc.enabled
                and sc.schedule_time == hm
                and weekday in sc.days
                and sc.last_triggered_minute != minute_key
            ):
                sc.last_triggered_minute = minute_key
                changed = True
                self.run_scene(sc.id)
                events.append(f"Automation '{sc.name}' ran at {hm}")

        if changed:
            self.store.save()
            self.notify_change()
        return events

    # ------------------------------------------------------------------
    # Diagnostics & Helpers
    # ------------------------------------------------------------------
    def run_network_diagnosis(self) -> dict[str, Any]:
        """Run real connectivity checks for LAN, DNS/Cloud, and active session."""
        lan_ip = "Unavailable"
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(1.5)
            sock.connect(("8.8.8.8", 80))
            lan_ip = sock.getsockname()[0]
            sock.close()
        except Exception:
            pass

        cloud_ok = False
        try:
            socket.create_connection(("apigw.iotbing.com", 443), timeout=3).close()
            cloud_ok = True
        except Exception:
            cloud_ok = False

        return {
            "lan_ip": lan_ip,
            "cloud_reachable": cloud_ok,
            "connection_mode": self.store.session.connection_mode,
            "device_count": len(self.store.devices),
            "online_count": sum(1 for d in self.store.devices if d.online),
            "tinytuya_ready": tinytuya is not None,
            "tuya_sharing_ready": LoginControl is not None,
        }

    @staticmethod
    def _build_light_from_dp_status(
        dev_id: str,
        name: str,
        category: str,
        product_name: str,
        online: bool,
        ip: str,
        local_key: str,
        status: dict[str, Any],
        source: str,
    ) -> SmartLight:
        dp_codes: dict[str, str] = {}

        switch_key = "switch_led" if "switch_led" in status else ("switch" if "switch" in status else "switch_led")
        dp_codes["switch"] = switch_key
        power = bool(status.get(switch_key, False))

        bright_key = "bright_value_v2" if "bright_value_v2" in status else ("bright_value" if "bright_value" in status else "bright_value_v2")
        dp_codes["bright"] = bright_key
        raw_bright = float(status.get(bright_key, 840 if "v2" in bright_key else 215))
        if "v2" in bright_key or raw_bright > 255:
            brightness = int(round(clamp(raw_bright / 10.0, 1, 100)))
        else:
            brightness = int(round(clamp(((raw_bright - 25.0) / 230.0) * 100.0, 1, 100)))

        temp_key = "temp_value_v2" if "temp_value_v2" in status else ("temp_value" if "temp_value" in status else "temp_value_v2")
        dp_codes["temp"] = temp_key
        raw_temp = float(status.get(temp_key, 940 if "v2" in temp_key else 240))
        if "v2" in temp_key or raw_temp > 255:
            color_temp = int(round(clamp(raw_temp / 10.0, 0, 100)))
        else:
            color_temp = int(round(clamp(raw_temp / 2.55, 0, 100)))

        colour_key = "colour_data_v2" if "colour_data_v2" in status else ("colour_data" if "colour_data" in status else "colour_data_v2")
        dp_codes["colour"] = colour_key
        hue, sat, col_v = parse_tuya_colour(status.get(colour_key))

        work_mode = str(status.get("work_mode", "white"))
        mode: LightMode = "colour" if work_mode == "colour" else "white"
        if mode == "colour" and col_v > 0:
            brightness = int(round(clamp(col_v, 1, 100)))

        countdown_key = "countdown_1" if "countdown_1" in status else "countdown"
        dp_codes["countdown"] = countdown_key
        timer_seconds = int(status.get(countdown_key, 0) or 0)

        return SmartLight(
            id=dev_id,
            name=name,
            room="All Devices",
            brand="Havells",
            model=product_name,
            category=category,
            online=online,
            power=power,
            mode=mode,
            brightness=brightness,
            color_temp=color_temp,
            hue=hue,
            saturation=sat,
            timer_seconds=timer_seconds,
            source=source,
            ip=ip,
            local_key=local_key,
            dp_codes=dp_codes,
        )
