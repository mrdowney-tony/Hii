"""Data models and color/temperature conversion utilities for DigiTap Desktop."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Literal
import colorsys
import json
import uuid


LightMode = Literal["white", "colour", "scene", "music"]


def clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def hsv_to_rgb(h: float, s: float, v: float) -> tuple[int, int, int]:
    """Convert h in [0, 360], s in [0, 100], v in [0, 100] -> RGB 0..255."""
    r, g, b = colorsys.hsv_to_rgb((h % 360.0) / 360.0, clamp(s / 100.0, 0.0, 1.0), clamp(v / 100.0, 0.0, 1.0))
    return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))


def rgb_to_hsv(r: int, g: int, b: int) -> tuple[float, float, float]:
    """Convert RGB 0..255 -> h in [0, 360], s in [0, 100], v in [0, 100]."""
    h, s, v = colorsys.rgb_to_hsv(clamp(r / 255.0, 0.0, 1.0), clamp(g / 255.0, 0.0, 1.0), clamp(b / 255.0, 0.0, 1.0))
    return round(h * 360.0, 1), round(s * 100.0, 1), round(v * 100.0, 1)


def temp_pct_to_rgb(temp_pct: int) -> tuple[int, int, int]:
    """Map warm-to-cool percentage (0=2700K warm amber, 100=6500K cool daylight) to RGB."""
    t = clamp(temp_pct / 100.0, 0.0, 1.0)
    if t <= 0.5:
        ratio = t / 0.5
        r = 255
        g = int(round(202 + (252 - 202) * ratio))
        b = int(round(122 + (245 - 122) * ratio))
    else:
        ratio = (t - 0.5) / 0.5
        r = int(round(255 - (255 - 207) * ratio))
        g = int(round(252 - (252 - 236) * ratio))
        b = int(round(245 + (255 - 245) * ratio))
    return r, g, b


def color_name_from_hsv(h: float, s: float) -> str:
    """Return a clean human-readable color name matching DigiTap UI badges."""
    if s < 15:
        return "Pure White"
    h = h % 360.0
    if h < 15 or h >= 345:
        return "Red"
    if h < 42:
        return "Orange"
    if h < 68:
        return "Yellow"
    if h < 155:
        return "Green"
    if h < 195:
        return "Cyan"
    if h < 255:
        return "Blue"
    if h < 290:
        return "Purple"
    return "Pink"


def parse_tuya_colour(raw: Any) -> tuple[float, float, float]:
    """Parse Tuya colour_data_v2 JSON or legacy 12-char hex string into (h[0..360], s[0..100], v[0..100])."""
    if isinstance(raw, dict):
        h = float(raw.get("h", 0))
        s = float(raw.get("s", 1000)) / 10.0
        v = float(raw.get("v", 1000)) / 10.0
        return clamp(h, 0, 360), clamp(s, 0, 100), clamp(v, 0, 100)
    if isinstance(raw, str):
        raw_str = raw.strip()
        if raw_str.startswith("{"):
            try:
                return parse_tuya_colour(json.loads(raw_str))
            except json.JSONDecodeError:
                pass
        if len(raw_str) == 12:
            try:
                h = int(raw_str[0:4], 16)
                s = int(raw_str[4:8], 16) / 10.0
                v = int(raw_str[8:12], 16) / 10.0
                return clamp(h, 0, 360), clamp(s, 0, 100), clamp(v, 0, 100)
            except ValueError:
                pass
    return 0.0, 100.0, 100.0


def format_tuya_colour_v2(h: float, s: float, v: float) -> str:
    """Format HSV (h:0..360, s:0..100, v:0..100) as Tuya colour_data_v2 JSON string."""
    payload = {
        "h": int(round(clamp(h, 0, 360))),
        "s": int(round(clamp(s, 0, 100) * 10)),
        "v": int(round(clamp(v, 1, 100) * 10)),
    }
    return json.dumps(payload, separators=(",", ":"))


@dataclass
class SmartLight:
    """Represents a Havells smart light (cloud, LAN, or virtual)."""

    id: str
    name: str
    room: str = "Bedroom"
    brand: str = "Havells"
    model: str = "Havells Smart LED Bulb 9W RGB+CCT"
    category: str = "dj"
    online: bool = True
    power: bool = True
    mode: LightMode = "white"
    brightness: int = 84        # 1..100
    color_temp: int = 94        # 0..100 (0=warm, 100=cool)
    hue: float = 0.0            # 0..360
    saturation: float = 100.0   # 0..100
    timer_seconds: int = 0
    active_scene_name: str = ""
    # Connection metadata
    source: str = "demo"        # "demo" | "tuya_sharing" | "tuya_cloud" | "local_lan"
    ip: str = ""
    local_key: str = ""
    protocol_version: str = "3.3"
    dp_codes: dict[str, str] = field(default_factory=dict)

    def current_rgb(self) -> tuple[int, int, int]:
        """Return the effective preview RGB color for the bulb."""
        if self.mode == "colour":
            return hsv_to_rgb(self.hue, self.saturation, 100.0)
        return temp_pct_to_rgb(self.color_temp)

    def status_summary(self) -> str:
        """Return compact telemetry line matching the DigiTap mobile Home cards."""
        if not self.online:
            return "Offline"
        state = "ON" if self.power else "OFF"
        if self.mode == "colour":
            cname = color_name_from_hsv(self.hue, self.saturation)
            return f"{state}  •  {cname}  •  {self.brightness}%  •  {self.timer_seconds}s"
        return f"{state}  •  ☀ {self.brightness}%  •  ◐ {self.color_temp}%  •  ⏱ {self.timer_seconds}s"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SmartLight":
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)


@dataclass
class SceneTask:
    """Single device action inside a Tap-to-Run or Automation scene."""

    device_id: str
    device_name: str
    power: bool = True
    mode: LightMode = "white"
    brightness: int = 84
    color_temp: int = 94
    hue: float = 0.0
    saturation: float = 100.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SceneTask":
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class SceneItem:
    """Represents a Tap-to-Run scene or scheduled Automation."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    name: str = "New Scene"
    kind: Literal["tap_to_run", "automation"] = "tap_to_run"
    enabled: bool = True
    schedule_time: str = "18:30"   # HH:MM 24h for automation
    days: list[str] = field(default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    tasks: list[SceneTask] = field(default_factory=list)
    cloud_scene_id: str = ""
    cloud_home_id: str = ""
    last_triggered_minute: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["tasks"] = [t.to_dict() for t in self.tasks]
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SceneItem":
        tasks = [SceneTask.from_dict(t) for t in data.get("tasks", [])]
        known = {f.name for f in cls.__dataclass_fields__.values() if f.name != "tasks"}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(tasks=tasks, **filtered)


@dataclass
class AccountSession:
    """Persisted user profile and backend connection credentials."""

    logged_in: bool = False
    email: str = ""
    display_name: str = ""
    region: str = "India"
    country_code: str = "91"
    user_code: str = ""
    connection_mode: Literal["demo", "tuya_sharing", "tuya_cloud", "local_lan"] = "demo"
    # Tuya Sharing QR session
    sharing_client_id: str = "HA_3y9q4ak7g4ephrvke"
    sharing_terminal_id: str = ""
    sharing_endpoint: str = ""
    sharing_token_info: dict[str, Any] = field(default_factory=dict)
    # Tuya Cloud OpenAPI credentials
    cloud_region: str = "in"
    cloud_access_id: str = ""
    cloud_access_secret: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AccountSession":
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class AppSettings:
    """User preferences matching DigiTap Settings screen."""

    touch_tone: bool = False
    app_notifications: bool = True
    temperature_unit: Literal["C", "F"] = "C"
    language: str = "English"
    white_presets: list[int] = field(default_factory=lambda: [10, 32, 60, 78, 90, 94])
    color_presets: list[list[float]] = field(
        default_factory=lambda: [
            [0.0, 100.0],
            [120.0, 100.0],
            [240.0, 100.0],
            [0.0, 0.0],
            [355.0, 95.0],
        ]
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppSettings":
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


# Built-in Havells/Lloyd/Crabtree/Standard device catalog for "Add Manually"
DEVICE_CATALOG: dict[str, list[dict[str, str]]] = {
    "Havells": [
        {"name": "Smart LED Bulb 9W RGB+CCT", "category": "dj", "model": "Havells Glaze / Adore RGB+CCT"},
        {"name": "Aurom Spot Light", "category": "dj", "model": "Havells Aurom Smart Spot"},
        {"name": "Smart Downlight 15W", "category": "dj", "model": "Havells Trim Smart Recessed"},
        {"name": "Smart LED Strip 5M", "category": "dd", "model": "Havells Neon Smart Strip"},
        {"name": "Smart Batten 20W", "category": "dj", "model": "Havells Smart Tubelight"},
        {"name": "Flamo-i", "category": "qn", "model": "Havells Smart Oil Heater"},
        {"name": "Vlamo-i", "category": "qn", "model": "Havells Smart Tower Heater"},
    ],
    "LLOYD": [
        {"name": "ASTA ELITE", "category": "sd", "model": "Lloyd Asta Elite Smart Vacuum"},
        {"name": "ASTA NEO", "category": "sd", "model": "Lloyd Asta Neo Smart Vacuum"},
        {"name": "ASTA PRIME", "category": "sd", "model": "Lloyd Asta Prime Smart Vacuum"},
    ],
    "Crabtree": [
        {"name": "Smart Dimmer Switch", "category": "kg", "model": "Crabtree Signia Smart Touch"},
        {"name": "Smart Scene Controller", "category": "cj", "model": "Crabtree Smart Scene Panel"},
    ],
    "Standard": [
        {"name": "Standard Smart Bulb RGBW", "category": "dj", "model": "Standard Wi-Fi + BLE Bulb"},
        {"name": "Standard Smart Plug 16A", "category": "cz", "model": "Standard Wi-Fi Power Plug"},
    ],
}

LIGHT_SCENE_PRESETS: list[dict[str, Any]] = [
    {"name": "Night", "mode": "white", "brightness": 12, "color_temp": 8, "hue": 30, "sat": 60, "accent": "#FFB74D"},
    {"name": "Read", "mode": "white", "brightness": 85, "color_temp": 68, "hue": 45, "sat": 20, "accent": "#FFE0B2"},
    {"name": "Working", "mode": "white", "brightness": 100, "color_temp": 96, "hue": 200, "sat": 10, "accent": "#B3E5FC"},
    {"name": "Leisure", "mode": "white", "brightness": 55, "color_temp": 35, "hue": 38, "sat": 40, "accent": "#FFD54F"},
    {"name": "Soft", "mode": "colour", "brightness": 45, "color_temp": 50, "hue": 280, "sat": 55, "accent": "#CE93D8"},
    {"name": "Colorful", "mode": "colour", "brightness": 100, "color_temp": 50, "hue": 350, "sat": 100, "accent": "#FF5252"},
    {"name": "Dazzling", "mode": "colour", "brightness": 100, "color_temp": 50, "hue": 185, "sat": 100, "accent": "#00E5FF"},
    {"name": "Gorgeous", "mode": "colour", "brightness": 92, "color_temp": 50, "hue": 315, "sat": 92, "accent": "#FF4081"},
]
