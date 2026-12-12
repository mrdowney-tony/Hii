"""Dark Light Control Studio matching DigiTap Android Screenshots 2 & 3."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..backend import DigiTapBackend
from ..models import LIGHT_SCENE_PRESETS, SmartLight, hsv_to_rgb, temp_pct_to_rgb
from .theme import ACTIVE_BLUE, STUDIO_CARD, STUDIO_SURFACE, STUDIO_TEXT, STUDIO_MUTED
from .widgets import (
    BrightnessSlider,
    ColorSpectrumPad,
    SmartBulbIcon,
    ToggleSwitch,
    WhiteTempPad,
)


class _DeviceInfoDialog(QDialog):
    """Dialog to edit Device Name, IP, Local Key, and Protocol Version."""

    def __init__(self, device: SmartLight, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Device Settings — {device.name}")
        self.setMinimumWidth(400)
        lay = QFormLayout(self)
        lay.setSpacing(10)

        self.name_edit = QLineEdit(device.name)
        self.id_lbl = QLabel(device.id)
        self.id_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.ip_edit = QLineEdit(device.ip)
        self.ip_edit.setPlaceholderText("e.g. 192.168.1.45")
        self.key_edit = QLineEdit(device.local_key)
        self.key_edit.setPlaceholderText("16-char Tuya Local Key")
        self.ver_edit = QLineEdit(device.protocol_version or "3.3")

        lay.addRow("Device Name:", self.name_edit)
        lay.addRow("Device ID:", self.id_lbl)
        lay.addRow("Local IP:", self.ip_edit)
        lay.addRow("Local Key:", self.key_edit)
        lay.addRow("Protocol Version:", self.ver_edit)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addRow(btns)


class LightControlView(QFrame):
    """Dark studio panel to control power, white temperature, RGB color, scenes, and timers."""

    backRequested = pyqtSignal()

    def __init__(self, backend: DigiTapBackend, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StudioRoot")
        self.backend = backend
        self._device_id: str = ""
        self._studio_tab = 0  # 0=Home(Color/White), 1=Scenes, 2=Music, 3=Timer
        self._music_timer = QTimer(self)
        self._music_timer.setInterval(900)
        self._music_timer.timeout.connect(self._pulse_music_step)
        self._music_hue = 0.0
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(16)

        # Top Header Bar
        top = QHBoxLayout()
        self.back_btn = QPushButton("‹   Back")
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_btn.setStyleSheet(
            f"QPushButton {{ background: {STUDIO_SURFACE}; color: {STUDIO_TEXT}; border: none; "
            "border-radius: 10px; padding: 8px 14px; font-weight: 600; }}"
            "QPushButton:hover { background: #343852; }"
        )
        self.back_btn.clicked.connect(self._on_back)
        top.addWidget(self.back_btn)

        self.title_lbl = QLabel("Bedroom light 1")
        self.title_lbl.setFont(QFont("Segoe UI", 19, QFont.Weight.Bold))
        self.title_lbl.setStyleSheet(f"color: {STUDIO_TEXT}; margin-left: 8px;")
        top.addWidget(self.title_lbl, 1)

        self.more_btn = QPushButton("•••")
        self.more_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.more_btn.setFixedSize(42, 36)
        self.more_btn.setStyleSheet(
            f"QPushButton {{ background: {STUDIO_SURFACE}; color: {STUDIO_TEXT}; border: none; "
            "border-radius: 10px; font-weight: bold; }}"
        )
        self.more_btn.clicked.connect(self._show_more_menu)
        top.addWidget(self.more_btn)
        root.addLayout(top)

        # Hero Split: Left Switch/Meta + Right Glowing Bulb
        hero = QHBoxLayout()
        hero.setSpacing(24)

        left_hero = QVBoxLayout()
        left_hero.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        sw_lbl = QLabel("Switch")
        sw_lbl.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        sw_lbl.setStyleSheet(f"color: {STUDIO_TEXT};")
        left_hero.addWidget(sw_lbl)

        self.power_switch = ToggleSwitch(checked=True, active_color=ACTIVE_BLUE, inactive_color="#3E4258", width=62, height=34)
        self.power_switch.toggled.connect(self._on_power_toggled)
        left_hero.addWidget(self.power_switch)

        self.hero_meta = QLabel("")
        self.hero_meta.setStyleSheet(f"color: {STUDIO_MUTED}; font-size: 12px; margin-top: 8px;")
        left_hero.addWidget(self.hero_meta)
        hero.addLayout(left_hero, 1)

        self.hero_bulb = SmartBulbIcon(hero=True)
        hero.addWidget(self.hero_bulb, 0, Qt.AlignmentFlag.AlignRight)
        root.addLayout(hero)

        # Studio Control Panel
        self.panel = QFrame()
        self.panel.setObjectName("StudioPanel")
        pl = QVBoxLayout(self.panel)
        pl.setContentsMargins(20, 16, 20, 20)
        pl.setSpacing(14)

        self.studio_stack = QStackedWidget()
        self.studio_stack.addWidget(self._build_adjust_page())   # 0: Color / White
        self.studio_stack.addWidget(self._build_scenes_page())   # 1: Scenes
        self.studio_stack.addWidget(self._build_music_page())    # 2: Music Rhythm
        self.studio_stack.addWidget(self._build_timer_page())    # 3: Timer / Schedule
        pl.addWidget(self.studio_stack, 1)

        root.addWidget(self.panel, 1)

        # Bottom Studio Mode Bar (matching Screenshot 2 & 3 bottom bar)
        bottom_nav = QFrame()
        bottom_nav.setObjectName("StudioBottomNav")
        bn = QHBoxLayout(bottom_nav)
        bn.setContentsMargins(16, 8, 16, 8)
        self._bottom_btns: list[QPushButton] = []
        items = [
            ("🏠  Home", 0),
            ("🎨  Scene", 1),
            ("🎵  Music", 2),
            ("⏱  Timer", 3),
        ]
        for label, idx in items:
            b = QPushButton(label)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _c=False, i=idx: self._switch_studio_tab(i))
            self._bottom_btns.append(b)
            bn.addWidget(b)
        root.addWidget(bottom_nav)
        self._style_bottom_nav()

    def _build_adjust_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        # Color | White segmented header
        seg = QHBoxLayout()
        seg.setSpacing(0)
        self.tab_color_btn = QPushButton("Color")
        self.tab_white_btn = QPushButton("White")
        for b in (self.tab_color_btn, self.tab_white_btn):
            b.setMinimumHeight(40)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tab_color_btn.clicked.connect(lambda: self._switch_adjust_mode("colour"))
        self.tab_white_btn.clicked.connect(lambda: self._switch_adjust_mode("white"))
        seg.addWidget(self.tab_color_btn)
        seg.addWidget(self.tab_white_btn)
        lay.addLayout(seg)

        # Quick Preset Circles Row + '+'
        self.preset_row = QHBoxLayout()
        self.preset_row.setSpacing(12)
        lay.addLayout(self.preset_row)

        # Pad Stack: WhiteTempPad vs ColorSpectrumPad
        self.pad_stack = QStackedWidget()
        self.white_pad = WhiteTempPad()
        self.white_pad.tempChanged.connect(self._on_white_preview)
        self.white_pad.tempReleased.connect(self._on_white_commit)
        self.color_pad = ColorSpectrumPad()
        self.color_pad.colorChanged.connect(self._on_color_preview)
        self.color_pad.colorReleased.connect(self._on_color_commit)
        self.pad_stack.addWidget(self.white_pad)   # 0
        self.pad_stack.addWidget(self.color_pad)   # 1
        lay.addWidget(self.pad_stack, 1)

        b_lbl = QLabel("Brightness")
        b_lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        b_lbl.setStyleSheet(f"color: {STUDIO_TEXT};")
        lay.addWidget(b_lbl)

        self.brightness_slider = BrightnessSlider()
        self.brightness_slider.valueChanged.connect(self._on_brightness_preview)
        self.brightness_slider.valueReleased.connect(self._on_brightness_commit)
        lay.addWidget(self.brightness_slider)

        return w

    def _build_scenes_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(12)
        lbl = QLabel("Lighting Scene Modes")
        lbl.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        lbl.setStyleSheet(f"color: {STUDIO_TEXT};")
        lay.addWidget(lbl)

        grid = QGridLayout()
        grid.setSpacing(12)
        for idx, preset in enumerate(LIGHT_SCENE_PRESETS):
            btn = QPushButton(f"●  {preset['name']}")
            btn.setMinimumHeight(56)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            accent = preset["accent"]
            btn.setStyleSheet(
                f"QPushButton {{ background: {STUDIO_SURFACE}; color: {STUDIO_TEXT}; "
                f"border: 1px solid #353952; border-left: 5px solid {accent}; "
                "border-radius: 12px; text-align: left; padding-left: 16px; font-weight: 600; font-size: 14px; }}"
                "QPushButton:hover { background: #32364E; }"
            )
            btn.clicked.connect(lambda _c=False, p=preset: self._apply_preset(p))
            grid.addWidget(btn, idx // 2, idx % 2)
        lay.addLayout(grid)
        lay.addStretch(1)
        return w

    def _build_music_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)
        title = QLabel("Dynamic Color Rhythm")
        title.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {STUDIO_TEXT};")
        lay.addWidget(title)

        desc = QLabel(
            "Cycles smooth ambient colors across your Havells RGB bulb in sync with desktop rhythm pulses."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color: {STUDIO_MUTED};")
        lay.addWidget(desc)

        self.music_toggle_btn = QPushButton("▶  Start Ambient Color Cycle")
        self.music_toggle_btn.setObjectName("PrimaryBlue")
        self.music_toggle_btn.setMinimumHeight(44)
        self.music_toggle_btn.clicked.connect(self._toggle_music_mode)
        lay.addWidget(self.music_toggle_btn)
        lay.addStretch(1)
        return w

    def _build_timer_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)
        title = QLabel("Countdown Timer")
        title.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {STUDIO_TEXT};")
        lay.addWidget(title)

        self.timer_status_lbl = QLabel("Active Timer: 0s")
        self.timer_status_lbl.setStyleSheet(f"color: {ACTIVE_BLUE}; font-size: 14px; font-weight: 600;")
        lay.addWidget(self.timer_status_lbl)

        quick_row = QHBoxLayout()
        for label, secs in [("15 min", 900), ("30 min", 1800), ("1 hour", 3600), ("Cancel (0s)", 0)]:
            b = QPushButton(label)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton {{ background: {STUDIO_SURFACE}; color: {STUDIO_TEXT}; border: none; "
                "border-radius: 10px; padding: 10px 14px; font-weight: 600; }}"
                "QPushButton:hover { background: #363A54; }"
            )
            b.clicked.connect(lambda _c=False, s=secs: self._set_countdown(s))
            quick_row.addWidget(b)
        lay.addLayout(quick_row)

        custom_row = QHBoxLayout()
        self.custom_mins = QSpinBox()
        self.custom_mins.setRange(1, 720)
        self.custom_mins.setValue(10)
        self.custom_mins.setSuffix(" min")
        custom_row.addWidget(self.custom_mins)

        apply_btn = QPushButton("Set Custom Timer")
        apply_btn.setObjectName("PrimaryBlue")
        apply_btn.clicked.connect(lambda: self._set_countdown(self.custom_mins.value() * 60))
        custom_row.addWidget(apply_btn)
        lay.addLayout(custom_row)
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------
    # State Sync & Handlers
    # ------------------------------------------------------------------
    def load_device(self, device_id: str) -> None:
        self._device_id = device_id
        self.refresh()

    def refresh(self) -> None:
        dev = self.backend.get_device(self._device_id)
        if not dev:
            return
        self.title_lbl.setText(dev.name)
        self.power_switch.setChecked(dev.power)
        self.hero_meta.setText(
            f"{dev.brand} • {dev.model}\n"
            f"Mode: {dev.mode.title()}  •  Timer: {dev.timer_seconds}s"
        )
        self.hero_bulb.set_state(dev.power, dev.online, dev.current_rgb(), dev.brightness)

        is_color = dev.mode == "colour"
        self.pad_stack.setCurrentIndex(1 if is_color else 0)
        self._style_adjust_tabs(is_color)

        self.white_pad.set_temp(dev.color_temp)
        self.color_pad.set_hsv(dev.hue, dev.saturation)
        accent = dev.current_rgb()
        self.brightness_slider.set_value(dev.brightness, accent)
        self.timer_status_lbl.setText(f"Active Timer: {dev.timer_seconds}s")
        self._rebuild_preset_dots(is_color)

    def _style_adjust_tabs(self, is_color: bool) -> None:
        active_css = (
            f"background: {STUDIO_CARD}; color: {ACTIVE_BLUE}; border: none; "
            "border-bottom: 2px solid #1677FF; font-size: 14px; font-weight: 700;"
        )
        inactive_css = (
            f"background: {STUDIO_SURFACE}; color: {STUDIO_TEXT}; border: none; "
            "border-radius: 10px; font-size: 14px; font-weight: 600;"
        )
        self.tab_color_btn.setStyleSheet(active_css if is_color else inactive_css)
        self.tab_white_btn.setStyleSheet(inactive_css if is_color else active_css)

    def _rebuild_preset_dots(self, is_color: bool) -> None:
        while self.preset_row.count():
            item = self.preset_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        settings = self.backend.store.settings
        if is_color:
            for h, s in settings.color_presets:
                r, g, b = hsv_to_rgb(h, s, 100.0)
                dot = QPushButton()
                dot.setFixedSize(34, 34)
                dot.setCursor(Qt.CursorShape.PointingHandCursor)
                dot.setStyleSheet(
                    f"QPushButton {{ background: rgb({r},{g},{b}); border-radius: 17px; "
                    "border: 2px solid rgba(255,255,255,0.25); }}"
                    "QPushButton:hover { border: 2px solid #FFFFFF; }"
                )
                dot.clicked.connect(lambda _c=False, hh=h, ss=s: self._select_color_preset(hh, ss))
                self.preset_row.addWidget(dot)
        else:
            for t in settings.white_presets:
                r, g, b = temp_pct_to_rgb(t)
                dot = QPushButton()
                dot.setFixedSize(34, 34)
                dot.setCursor(Qt.CursorShape.PointingHandCursor)
                dot.setStyleSheet(
                    f"QPushButton {{ background: rgb({r},{g},{b}); border-radius: 17px; "
                    "border: 2px solid rgba(255,255,255,0.25); }}"
                    "QPushButton:hover { border: 2px solid #FFFFFF; }"
                )
                dot.clicked.connect(lambda _c=False, tt=t: self._select_white_preset(tt))
                self.preset_row.addWidget(dot)

        add_preset = QPushButton("+")
        add_preset.setFixedSize(34, 34)
        add_preset.setCursor(Qt.CursorShape.PointingHandCursor)
        add_preset.setToolTip("Save current setting as preset")
        add_preset.setStyleSheet(
            f"QPushButton {{ background: {STUDIO_SURFACE}; color: #FFFFFF; border-radius: 17px; "
            "font-size: 18px; font-weight: bold; border: none; }}"
        )
        add_preset.clicked.connect(self._save_current_preset)
        self.preset_row.addWidget(add_preset)
        self.preset_row.addStretch(1)

    def _switch_adjust_mode(self, mode: str) -> None:
        dev = self.backend.get_device(self._device_id)
        if not dev:
            return
        if mode == "colour":
            self.backend.set_color(dev.id, dev.hue, dev.saturation, dev.brightness)
        else:
            self.backend.set_white(dev.id, dev.brightness, dev.color_temp)
        self.refresh()

    def _switch_studio_tab(self, idx: int) -> None:
        self._studio_tab = idx
        self.studio_stack.setCurrentIndex(idx)
        self._style_bottom_nav()

    def _style_bottom_nav(self) -> None:
        for i, btn in enumerate(self._bottom_btns):
            active = i == self._studio_tab
            btn.setStyleSheet(
                f"QPushButton {{ background: {'#323650' if active else 'transparent'}; "
                f"color: {'#FFFFFF' if active else STUDIO_MUTED}; border: none; "
                "border-radius: 10px; padding: 8px 16px; font-weight: 600; }}"
            )

    def _on_power_toggled(self, val: bool) -> None:
        self.backend.set_power(self._device_id, val)
        self.refresh()

    def _on_white_preview(self, temp: int) -> None:
        dev = self.backend.get_device(self._device_id)
        if dev:
            self.hero_bulb.set_state(True, dev.online, temp_pct_to_rgb(temp), dev.brightness)
            self.brightness_slider.set_value(dev.brightness, temp_pct_to_rgb(temp))

    def _on_white_commit(self, temp: int) -> None:
        dev = self.backend.get_device(self._device_id)
        if dev:
            self.backend.set_white(dev.id, dev.brightness, temp)
            self.refresh()

    def _on_color_preview(self, hue: float, sat: float) -> None:
        dev = self.backend.get_device(self._device_id)
        if dev:
            rgb = hsv_to_rgb(hue, sat, 100.0)
            self.hero_bulb.set_state(True, dev.online, rgb, dev.brightness)
            self.brightness_slider.set_value(dev.brightness, rgb)

    def _on_color_commit(self, hue: float, sat: float) -> None:
        dev = self.backend.get_device(self._device_id)
        if dev:
            self.backend.set_color(dev.id, hue, sat, dev.brightness)
            self.refresh()

    def _on_brightness_preview(self, val: int) -> None:
        dev = self.backend.get_device(self._device_id)
        if dev:
            self.hero_bulb.set_state(True, dev.online, dev.current_rgb(), val)

    def _on_brightness_commit(self, val: int) -> None:
        self.backend.set_brightness(self._device_id, val)
        self.refresh()

    def _select_white_preset(self, temp: int) -> None:
        dev = self.backend.get_device(self._device_id)
        if dev:
            self.backend.set_white(dev.id, dev.brightness, temp)
            self.refresh()

    def _select_color_preset(self, hue: float, sat: float) -> None:
        dev = self.backend.get_device(self._device_id)
        if dev:
            self.backend.set_color(dev.id, hue, sat, dev.brightness)
            self.refresh()

    def _save_current_preset(self) -> None:
        dev = self.backend.get_device(self._device_id)
        if not dev:
            return
        settings = self.backend.store.settings
        if dev.mode == "colour":
            settings.color_presets.append([dev.hue, dev.saturation])
            settings.color_presets = settings.color_presets[-8:]
        else:
            settings.white_presets.append(dev.color_temp)
            settings.white_presets = settings.white_presets[-8:]
        self.backend.store.save()
        self.refresh()

    def _apply_preset(self, preset: dict) -> None:
        self.backend.apply_scene_preset(self._device_id, preset)
        self.refresh()

    def _toggle_music_mode(self) -> None:
        if self._music_timer.isActive():
            self._music_timer.stop()
            self.music_toggle_btn.setText("▶  Start Ambient Color Cycle")
        else:
            self._music_timer.start()
            self.music_toggle_btn.setText("⏹  Stop Ambient Color Cycle")

    def _pulse_music_step(self) -> None:
        self._music_hue = (self._music_hue + 35.0) % 360.0
        dev = self.backend.get_device(self._device_id)
        if dev:
            self.backend.set_color(dev.id, self._music_hue, 92.0, dev.brightness)
            self.refresh()

    def _set_countdown(self, secs: int) -> None:
        self.backend.set_timer(self._device_id, secs)
        self.refresh()

    def _show_more_menu(self) -> None:
        dev = self.backend.get_device(self._device_id)
        if not dev:
            return
        menu = QMenu(self)
        act_edit = menu.addAction("Edit Device / Local Key & IP")
        act_online = menu.addAction("Mark Online" if not dev.online else "Simulate Offline")
        act_del = menu.addAction("Remove Device")
        chosen = menu.exec(self.more_btn.mapToGlobal(self.more_btn.rect().bottomRight()))
        if chosen == act_edit:
            dlg = _DeviceInfoDialog(dev, self)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self.backend.rename_device(dev.id, dlg.name_edit.text())
                self.backend.update_device_network(
                    dev.id, dlg.ip_edit.text(), dlg.key_edit.text(), dlg.ver_edit.text()
                )
                self.refresh()
        elif chosen == act_online:
            self.backend.set_device_online(dev.id, not dev.online)
            self.refresh()
        elif chosen == act_del:
            res = QMessageBox.question(self, "Remove Device", f"Remove '{dev.name}' from DigiTap?")
            if res == QMessageBox.StandardButton.Yes:
                self.backend.remove_device(dev.id)
                self._on_back()

    def _on_back(self) -> None:
        self._music_timer.stop()
        self.backRequested.emit()
