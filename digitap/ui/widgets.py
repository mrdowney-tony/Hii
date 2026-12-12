"""Custom interactive PyQt6 widgets for Havells DigiTap Desktop."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from ..models import clamp, color_name_from_hsv, hsv_to_rgb, temp_pct_to_rgb
from .theme import ACTIVE_BLUE


class ToggleSwitch(QWidget):
    """Smooth pill toggle switch matching DigiTap mobile controls."""

    toggled = pyqtSignal(bool)

    def __init__(
        self,
        checked: bool = False,
        active_color: str = ACTIVE_BLUE,
        inactive_color: str = "#CBD5E1",
        width: int = 50,
        height: int = 28,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._checked = checked
        self._active_color = QColor(active_color)
        self._inactive_color = QColor(inactive_color)
        self.setFixedSize(width, height)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, val: bool) -> None:
        if self._checked != bool(val):
            self._checked = bool(val)
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._checked = not self._checked
            self.update()
            self.toggled.emit(self._checked)
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        r = h / 2.0
        track_color = self._active_color if self._checked else self._inactive_color
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track_color)
        p.drawRoundedRect(QRectF(0, 0, w, h), r, r)

        knob_d = h - 6
        knob_x = w - knob_d - 3 if self._checked else 3
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(knob_x, 3, knob_d, knob_d))


class SmartBulbIcon(QWidget):
    """Vector smart LED bulb with dynamic glow reflecting live color, warmth, and brightness."""

    def __init__(self, size: int = 56, hero: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._hero = hero
        self._power = True
        self._online = True
        self._rgb = (240, 248, 255)
        self._brightness = 84
        self._rainbow_badge = False
        if hero:
            self.setFixedSize(160, 185)
        else:
            self.setFixedSize(size, size)

    def set_state(
        self,
        power: bool,
        online: bool,
        rgb: tuple[int, int, int],
        brightness: int,
        rainbow_badge: bool = False,
    ) -> None:
        self._power = power
        self._online = online
        self._rgb = rgb
        self._brightness = brightness
        self._rainbow_badge = rainbow_badge
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx = w / 2.0

        is_lit = self._online and self._power
        r, g, b = self._rgb
        intensity = clamp(self._brightness / 100.0, 0.15, 1.0) if is_lit else 0.0

        # Ambient glow behind bulb when ON
        if is_lit:
            glow_r = min(w, h) * (0.48 if self._hero else 0.44)
            glow_cy = h * 0.36
            grad = QRadialGradient(QPointF(cx, glow_cy), glow_r)
            grad.setColorAt(0.0, QColor(r, g, b, int(190 * intensity)))
            grad.setColorAt(0.55, QColor(r, g, b, int(75 * intensity)))
            grad.setColorAt(1.0, QColor(r, g, b, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(grad)
            p.drawEllipse(QPointF(cx, glow_cy), glow_r, glow_r)

        # Bulb dome + neck proportions
        dome_r = w * (0.28 if self._hero else 0.29)
        dome_cy = h * 0.34
        neck_top_y = dome_cy + dome_r * 0.68
        neck_bot_y = h * 0.71
        neck_half_w = dome_r * 0.42

        dome_path = QPainterPath()
        dome_path.addEllipse(QPointF(cx, dome_cy), dome_r, dome_r * 1.04)

        neck_path = QPainterPath()
        neck_path.moveTo(cx - dome_r * 0.85, dome_cy + dome_r * 0.45)
        neck_path.lineTo(cx - neck_half_w, neck_top_y + (neck_bot_y - neck_top_y) * 0.35)
        neck_path.lineTo(cx - neck_half_w * 0.92, neck_bot_y)
        neck_path.lineTo(cx + neck_half_w * 0.92, neck_bot_y)
        neck_path.lineTo(cx + neck_half_w, neck_top_y + (neck_bot_y - neck_top_y) * 0.35)
        neck_path.lineTo(cx + dome_r * 0.85, dome_cy + dome_r * 0.45)
        neck_path.closeSubpath()

        # Fill dome
        if self._rainbow_badge and not self._hero:
            dome_grad = QLinearGradient(cx - dome_r, dome_cy - dome_r, cx + dome_r, dome_cy + dome_r)
            dome_grad.setColorAt(0.0, QColor("#6EF3D6"))
            dome_grad.setColorAt(0.45, QColor("#74B9FF"))
            dome_grad.setColorAt(0.8, QColor("#E082EA"))
            dome_grad.setColorAt(1.0, QColor("#FFB8D0"))
            p.setBrush(dome_grad)
        elif is_lit:
            dome_grad = QRadialGradient(QPointF(cx - dome_r * 0.25, dome_cy - dome_r * 0.25), dome_r * 1.35)
            dome_grad.setColorAt(0.0, QColor(255, 255, 255))
            dome_grad.setColorAt(0.55, QColor(r, g, b))
            dome_grad.setColorAt(1.0, QColor(int(r * 0.82), int(g * 0.82), int(b * 0.82)))
            p.setBrush(dome_grad)
        else:
            dome_grad = QRadialGradient(QPointF(cx - dome_r * 0.25, dome_cy - dome_r * 0.25), dome_r * 1.35)
            dome_grad.setColorAt(0.0, QColor("#EEF1F6"))
            dome_grad.setColorAt(1.0, QColor("#C8CFD9"))
            p.setBrush(dome_grad)

        p.setPen(QPen(QColor(255, 255, 255, 110), 1.2))
        p.drawPath(dome_path.united(neck_path))

        # Lower white collar (E27 body)
        collar_y = h * 0.56
        collar = QPainterPath()
        collar.moveTo(cx - dome_r * 0.72, collar_y)
        collar.lineTo(cx + dome_r * 0.72, collar_y)
        collar.lineTo(cx + neck_half_w * 0.92, neck_bot_y)
        collar.lineTo(cx - neck_half_w * 0.92, neck_bot_y)
        collar.closeSubpath()
        collar_grad = QLinearGradient(cx - dome_r * 0.6, collar_y, cx + dome_r * 0.6, collar_y)
        collar_grad.setColorAt(0.0, QColor("#D5DCE6"))
        collar_grad.setColorAt(0.45, QColor("#FFFFFF"))
        collar_grad.setColorAt(1.0, QColor("#BCC5D3"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(collar_grad)
        p.drawPath(collar)

        # Screw base
        base_w = neck_half_w * 1.65
        base_h = h * 0.14
        base_x = cx - base_w / 2.0
        base_y = neck_bot_y
        base_grad = QLinearGradient(base_x, base_y, base_x + base_w, base_y)
        base_grad.setColorAt(0.0, QColor("#7D8590"))
        base_grad.setColorAt(0.5, QColor("#D0D7DE"))
        base_grad.setColorAt(1.0, QColor("#6E7681"))
        p.setBrush(base_grad)
        p.drawRoundedRect(QRectF(base_x, base_y, base_w, base_h), 3, 3)

        p.setPen(QPen(QColor("#57606A"), 1.1))
        for i in range(1, 4):
            yy = base_y + (base_h * i / 4.0)
            p.drawLine(QPointF(base_x + 1, yy), QPointF(base_x + base_w - 1, yy))

        # Tip contact
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#484F58"))
        tip_w = base_w * 0.45
        p.drawRoundedRect(QRectF(cx - tip_w / 2.0, base_y + base_h - 1, tip_w, h * 0.04), 2, 2)


class WhiteTempPad(QWidget):
    """Interactive Warm-to-Cool white temperature gradient pad with floating % badge."""

    tempChanged = pyqtSignal(int)
    tempReleased = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._temp = 94
        self._pos_y = 0.5
        self.setMinimumHeight(155)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def set_temp(self, temp: int) -> None:
        self._temp = int(clamp(temp, 0, 100))
        self.update()

    def _update_from_point(self, pt: QPointF) -> int:
        x_ratio = clamp(pt.x() / max(1.0, self.width()), 0.0, 1.0)
        self._pos_y = clamp(pt.y() / max(1.0, self.height()), 0.15, 0.85)
        self._temp = int(round(x_ratio * 100))
        self.update()
        return self._temp

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            val = self._update_from_point(event.position())
            self.tempChanged.emit(val)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            val = self._update_from_point(event.position())
            self.tempChanged.emit(val)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            val = self._update_from_point(event.position())
            self.tempReleased.emit(val)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), 14, 14)
        p.setClipPath(path)

        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.0, QColor("#FFD074"))
        grad.setColorAt(0.52, QColor("#FFFFFF"))
        grad.setColorAt(1.0, QColor("#CBEBFF"))
        p.fillRect(QRectF(0, 0, w, h), grad)

        # Floating % pill badge top-left
        badge_rect = QRectF(12, 12, 54, 24)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 95))
        p.drawRoundedRect(badge_rect, 12, 12)
        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        p.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"{self._temp}%")

        # Selector circle
        kx = clamp((self._temp / 100.0) * w, 20, w - 20)
        ky = clamp(self._pos_y * h, 20, h - 20)
        r, g, b = temp_pct_to_rgb(self._temp)
        p.setPen(QPen(QColor("#FFFFFF"), 3.5))
        p.setBrush(QColor(r, g, b))
        p.drawEllipse(QPointF(kx, ky), 16, 16)


class ColorSpectrumPad(QWidget):
    """Interactive 2D HSV rainbow-to-white color spectrum pad with color name badge."""

    colorChanged = pyqtSignal(float, float)
    colorReleased = pyqtSignal(float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._hue = 0.0
        self._sat = 100.0
        self.setMinimumHeight(155)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def set_hsv(self, hue: float, sat: float) -> None:
        self._hue = hue % 360.0
        self._sat = clamp(sat, 0.0, 100.0)
        self.update()

    def _update_from_point(self, pt: QPointF) -> tuple[float, float]:
        x_ratio = clamp(pt.x() / max(1.0, self.width()), 0.0, 1.0)
        y_ratio = clamp(pt.y() / max(1.0, self.height()), 0.0, 1.0)
        self._hue = round(x_ratio * 360.0, 1)
        self._sat = round(y_ratio * 100.0, 1)
        self.update()
        return self._hue, self._sat

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            h, s = self._update_from_point(event.position())
            self.colorChanged.emit(h, s)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            h, s = self._update_from_point(event.position())
            self.colorChanged.emit(h, s)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            h, s = self._update_from_point(event.position())
            self.colorReleased.emit(h, s)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), 14, 14)
        p.setClipPath(path)

        hue_grad = QLinearGradient(0, 0, w, 0)
        hue_grad.setColorAt(0.00, QColor("#FF0000"))
        hue_grad.setColorAt(0.17, QColor("#FFFF00"))
        hue_grad.setColorAt(0.33, QColor("#00FF00"))
        hue_grad.setColorAt(0.50, QColor("#00FFFF"))
        hue_grad.setColorAt(0.67, QColor("#0000FF"))
        hue_grad.setColorAt(0.83, QColor("#FF00FF"))
        hue_grad.setColorAt(1.00, QColor("#FF0000"))
        p.fillRect(QRectF(0, 0, w, h), hue_grad)

        white_grad = QLinearGradient(0, 0, 0, h)
        white_grad.setColorAt(0.0, QColor(255, 255, 255, 245))
        white_grad.setColorAt(0.88, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(0, 0, w, h), white_grad)

        # Color name badge top-left
        cname = color_name_from_hsv(self._hue, self._sat)
        badge_rect = QRectF(12, 12, max(54, len(cname) * 9 + 20), 24)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 105))
        p.drawRoundedRect(badge_rect, 12, 12)
        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        p.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, cname)

        kx = clamp((self._hue / 360.0) * w, 18, w - 18)
        ky = clamp((self._sat / 100.0) * h, 18, h - 18)
        r, g, b = hsv_to_rgb(self._hue, self._sat, 100.0)
        p.setPen(QPen(QColor("#FFFFFF"), 3.5))
        p.setBrush(QColor(r, g, b))
        p.drawEllipse(QPointF(kx, ky), 16, 16)


class BrightnessSlider(QWidget):
    """Custom thick pill brightness bar matching Screenshot 2 & 3."""

    valueChanged = pyqtSignal(int)
    valueReleased = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = 84
        self._accent_rgb = (203, 213, 225)
        self.setFixedHeight(52)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_value(self, val: int, accent_rgb: tuple[int, int, int] | None = None) -> None:
        self._value = int(clamp(val, 1, 100))
        if accent_rgb is not None:
            self._accent_rgb = accent_rgb
        self.update()

    def _update_from_x(self, x: float) -> int:
        ratio = clamp(x / max(1.0, self.width()), 0.01, 1.0)
        self._value = int(clamp(round(ratio * 100), 1, 100))
        self.update()
        return self._value

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            val = self._update_from_x(event.position().x())
            self.valueChanged.emit(val)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            val = self._update_from_x(event.position().x())
            self.valueChanged.emit(val)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            val = self._update_from_x(event.position().x())
            self.valueReleased.emit(val)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), 14, 14)
        p.setClipPath(path)

        p.fillRect(QRectF(0, 0, w, h), QColor("#2D3044"))

        fill_w = (self._value / 100.0) * w
        r, g, b = self._accent_rgb
        fill_grad = QLinearGradient(0, 0, fill_w, 0)
        fill_grad.setColorAt(0.0, QColor("#3B3E54"))
        fill_grad.setColorAt(1.0, QColor(r, g, b))
        p.fillRect(QRectF(0, 0, fill_w, h), fill_grad)

        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        p.drawText(QRectF(18, 0, w - 36, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, f"☀   {self._value}%")


class RadarWidget(QWidget):
    """Animated blue radar scanner matching the Add Device screen."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._angle = 0.0
        self._active = False
        self.setFixedSize(190, 190)
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._step)

    def start(self) -> None:
        self._active = True
        self._timer.start()
        self.update()

    def stop(self) -> None:
        self._active = False
        self._timer.stop()
        self.update()

    def _step(self) -> None:
        self._angle = (self._angle + 4.5) % 360.0
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        outer_r = min(w, h) / 2.0 - 8

        # Concentric soft circles
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(22, 119, 255, 18))
        p.drawEllipse(QPointF(cx, cy), outer_r, outer_r)
        p.setBrush(QColor(22, 119, 255, 22))
        p.drawEllipse(QPointF(cx, cy), outer_r * 0.62, outer_r * 0.62)

        if self._active:
            sweep = QConicalGradient(QPointF(cx, cy), -self._angle)
            sweep.setColorAt(0.0, QColor(22, 119, 255, 95))
            sweep.setColorAt(0.22, QColor(22, 119, 255, 0))
            sweep.setColorAt(1.0, QColor(22, 119, 255, 0))
            p.setBrush(QBrush(sweep))
            p.drawEllipse(QPointF(cx, cy), outer_r, outer_r)

            import math
            rad = math.radians(self._angle)
            ex = cx + outer_r * math.cos(rad)
            ey = cy + outer_r * math.sin(rad)
            p.setPen(QPen(QColor(22, 119, 255), 2.0))
            p.drawLine(QPointF(cx, cy), QPointF(ex, ey))

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(22, 119, 255))
        p.drawEllipse(QPointF(cx, cy), 4.5, 4.5)
