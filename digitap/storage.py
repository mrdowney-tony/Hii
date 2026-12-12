"""Persistent JSON configuration & state store for DigiTap Desktop."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import os

from .models import AccountSession, AppSettings, SceneItem, SceneTask, SmartLight


def default_config_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        base = Path(appdata) / "DigiTapDesktop"
    else:
        base = Path.home() / ".digitap_desktop"
    base.mkdir(parents=True, exist_ok=True)
    return base / "config.json"


def make_demo_devices() -> list[SmartLight]:
    """Create initial demo lights matching the user's DigiTap mobile screenshots."""
    return [
        SmartLight(
            id="demo-bedroom-1",
            name="Bedroom light 1",
            room="Bedroom",
            brand="Havells",
            model="Havells Smart LED Bulb 9W RGB+CCT",
            online=True,
            power=True,
            mode="white",
            brightness=84,
            color_temp=94,
            hue=0.0,
            saturation=100.0,
            timer_seconds=0,
            source="demo",
        ),
        SmartLight(
            id="demo-bedroom-2",
            name="Bedroom light 2",
            room="Bedroom",
            brand="Havells",
            model="Havells Smart LED Bulb 9W RGB+CCT",
            online=False,
            power=False,
            mode="white",
            brightness=70,
            color_temp=50,
            hue=210.0,
            saturation=100.0,
            timer_seconds=0,
            source="demo",
        ),
    ]


def make_demo_scenes() -> list[SceneItem]:
    """Create initial sample automation matching the Scene screenshot."""
    return [
        SceneItem(
            id="scene-light-on",
            name="light on",
            kind="automation",
            enabled=True,
            schedule_time="18:15",
            tasks=[
                SceneTask(
                    device_id="demo-bedroom-1",
                    device_name="Bedroom light 1",
                    power=True,
                    mode="white",
                    brightness=84,
                    color_temp=94,
                ),
                SceneTask(
                    device_id="demo-bedroom-2",
                    device_name="Bedroom light 2",
                    power=True,
                    mode="white",
                    brightness=84,
                    color_temp=94,
                ),
            ],
        )
    ]


class ConfigStore:
    """Loads and saves DigiTap Desktop session, devices, scenes, and settings."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else default_config_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.session: AccountSession = AccountSession()
        self.settings: AppSettings = AppSettings()
        self.devices: list[SmartLight] = []
        self.scenes: list[SceneItem] = []
        self.messages: list[dict[str, str]] = [
            {
                "title": "Welcome to Havells DigiTap Desktop",
                "body": "Sign in with your email and link your Havells smart lights via DigiTap QR User Code, Cloud API, or Local Wi-Fi.",
                "time": "Just now",
            }
        ]
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            self.devices = make_demo_devices()
            self.scenes = make_demo_scenes()
            return
        try:
            raw: dict[str, Any] = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.devices = make_demo_devices()
            self.scenes = make_demo_scenes()
            return

        self.session = AccountSession.from_dict(raw.get("session", {}))
        self.settings = AppSettings.from_dict(raw.get("settings", {}))
        self.devices = [SmartLight.from_dict(d) for d in raw.get("devices", [])]
        self.scenes = [SceneItem.from_dict(s) for s in raw.get("scenes", [])]
        if raw.get("messages"):
            self.messages = raw["messages"]
        if not self.devices and self.session.connection_mode == "demo":
            self.devices = make_demo_devices()

    def save(self) -> None:
        payload = {
            "session": self.session.to_dict(),
            "settings": self.settings.to_dict(),
            "devices": [d.to_dict() for d in self.devices],
            "scenes": [s.to_dict() for s in self.scenes],
            "messages": self.messages[:50],
        }
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def clear_cache(self) -> int:
        """Clear non-essential cached messages/timestamps and return approximate freed bytes."""
        before = self.path.stat().st_size if self.path.exists() else 0
        self.messages = self.messages[:5]
        for s in self.scenes:
            s.last_triggered_minute = ""
        self.save()
        after = self.path.stat().st_size if self.path.exists() else 0
        return max(0, before - after)
