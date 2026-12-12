"""Home ('All Devices') View matching DigiTap Android Screenshot 1 & 4."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..backend import DigiTapBackend
from ..models import SmartLight
from .theme import ACTIVE_GREEN, HAVELLS_RED, TEXT_MUTED, TEXT_SECONDARY
from .widgets import SmartBulbIcon


class DeviceCard(QFrame):
    """Individual smart light card matching Screenshot 1."""

    openRequested = pyqtSignal(str)
    powerToggled = pyqtSignal(str, bool)

    def __init__(self, device: SmartLight, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.device = device
        self.setObjectName("Card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(104)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(16)

        self.bulb_icon = SmartBulbIcon(size=54, hero=False)
        self.bulb_icon.set_state(
            power=device.power,
            online=device.online,
            rgb=device.current_rgb(),
            brightness=device.brightness,
            rainbow_badge=not device.power or not device.online,
        )
        lay.addWidget(self.bulb_icon)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        self.name_lbl = QLabel(device.name)
        self.name_lbl.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        info_col.addWidget(self.name_lbl)

        self.status_lbl = QLabel(device.status_summary())
        self.status_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        info_col.addWidget(self.status_lbl)

        tag_text = {
            "demo": "Virtual / Demo",
            "tuya_sharing": "DigiTap Cloud",
            "tuya_cloud": "Tuya OpenAPI",
            "local_lan": f"Local Wi-Fi ({device.ip or 'Auto'})",
        }.get(device.source, device.source)
        self.meta_lbl = QLabel(f"{device.room}  •  {tag_text}")
        self.meta_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px;")
        info_col.addWidget(self.meta_lbl)
        lay.addLayout(info_col, 1)

        # Circular power button matching Screenshot 1
        self.power_btn = QPushButton("⏻")
        self.power_btn.setFixedSize(42, 42)
        self.power_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._style_power_btn()
        self.power_btn.clicked.connect(self._on_power_click)
        lay.addWidget(self.power_btn)

    def _style_power_btn(self) -> None:
        if not self.device.online:
            self.power_btn.setStyleSheet(
                "QPushButton { background: #EEF0F5; color: #9CA3AF; border: none; "
                "border-radius: 21px; font-size: 17px; font-weight: bold; }"
            )
        elif self.device.power:
            self.power_btn.setStyleSheet(
                f"QPushButton {{ background: {ACTIVE_GREEN}; color: #FFFFFF; border: none; "
                "border-radius: 21px; font-size: 17px; font-weight: bold; }}"
                "QPushButton:hover { background: #009E68; }"
            )
        else:
            self.power_btn.setStyleSheet(
                "QPushButton { background: #E2E8F0; color: #475569; border: none; "
                "border-radius: 21px; font-size: 17px; font-weight: bold; }"
                "QPushButton:hover { background: #CBD5E1; }"
            )

    def _on_power_click(self) -> None:
        self.powerToggled.emit(self.device.id, not self.device.power)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if child is not self.power_btn:
                self.openRequested.emit(self.device.id)
        super().mouseReleaseEvent(event)


class HomeView(QWidget):
    """Desktop 'All Devices' dashboard."""

    openDevice = pyqtSignal(str)
    openAddDevice = pyqtSignal()
    openCreateScene = pyqtSignal()
    openAccountLink = pyqtSignal()

    def __init__(self, backend: DigiTapBackend, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.backend = backend
        self._active_room = "All Devices"
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(18)

        # Header row
        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.title_lbl = QLabel("All Devices")
        self.title_lbl.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title_col.addWidget(self.title_lbl)

        self.subtitle_lbl = QLabel("")
        self.subtitle_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        title_col.addWidget(self.subtitle_lbl)
        header.addLayout(title_col, 1)

        self.sync_btn = QPushButton("↻  Refresh / Sync")
        self.sync_btn.setObjectName("SecondaryBtn")
        self.sync_btn.clicked.connect(self._on_sync)
        header.addWidget(self.sync_btn)

        self.plus_btn = QPushButton("+")
        self.plus_btn.setObjectName("PlusBtn")
        self.plus_btn.setFixedSize(36, 36)
        self.plus_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plus_btn.clicked.connect(self._show_plus_menu)
        header.addWidget(self.plus_btn)
        root.addLayout(header)

        # Room filter bar
        self.room_bar = QHBoxLayout()
        self.room_bar.setSpacing(8)
        root.addLayout(self.room_bar)

        # Scrollable Grid of Device Cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 0, 4, 0)
        self.grid.setSpacing(16)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.grid_host)
        root.addWidget(scroll, 1)

        self.refresh()

    def _show_plus_menu(self) -> None:
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 6px; }"
            "QMenu::item { padding: 9px 22px; border-radius: 8px; font-weight: 600; }"
            "QMenu::item:selected { background: #FDF0F1; color: #D91B24; }"
        )
        act_add = menu.addAction("💡  Add Device")
        act_scene = menu.addAction("⚡  Create Scene")
        act_scan = menu.addAction("📷  Scan / Link DigiTap Account")

        chosen = menu.exec(self.plus_btn.mapToGlobal(self.plus_btn.rect().bottomRight()))
        if chosen == act_add:
            self.openAddDevice.emit()
        elif chosen == act_scene:
            self.openCreateScene.emit()
        elif chosen == act_scan:
            self.openAccountLink.emit()

    def _on_sync(self) -> None:
        if self.backend._sharing_manager is not None:
            self.backend.sync_sharing_devices()
        elif self.backend._tuya_cloud is not None:
            sess = self.backend.store.session
            self.backend.connect_tuya_cloud(sess.cloud_region, sess.cloud_access_id, sess.cloud_access_secret)
        self.refresh()

    def _set_room(self, room: str) -> None:
        self._active_room = room
        self.refresh()

    def refresh(self) -> None:
        devices = self.backend.store.devices
        sess = self.backend.store.session
        online_count = sum(1 for d in devices if d.online)
        on_count = sum(1 for d in devices if d.online and d.power)
        self.subtitle_lbl.setText(
            f"{sess.email or 'Signed in'}  •  {sess.region}  •  {len(devices)} device(s) ({online_count} online, {on_count} on)"
        )

        # Rebuild room chips
        while self.room_bar.count():
            item = self.room_bar.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        rooms = ["All Devices"]
        for d in devices:
            if d.room and d.room not in rooms:
                rooms.append(d.room)

        for r in rooms:
            btn = QPushButton(r)
            active = r == self._active_room
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                f"QPushButton {{ padding: 6px 14px; border-radius: 14px; font-weight: 600; "
                f"border: 1px solid {'transparent' if active else '#E2E8F0'}; "
                f"background: {HAVELLS_RED if active else '#FFFFFF'}; "
                f"color: {'#FFFFFF' if active else TEXT_SECONDARY}; }}"
            )
            btn.clicked.connect(lambda _checked=False, name=r: self._set_room(name))
            self.room_bar.addWidget(btn)
        self.room_bar.addStretch(1)

        # Rebuild device grid
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        filtered = [d for d in devices if self._active_room == "All Devices" or d.room == self._active_room]
        if not filtered:
            empty = QLabel("No smart lights yet. Click '+' -> Add Device to pair or add a Havells light.")
            empty.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 14px; padding: 36px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid.addWidget(empty, 0, 0, 1, 2)
            return

        cols = 2
        for idx, dev in enumerate(filtered):
            card = DeviceCard(dev)
            card.openRequested.connect(self.openDevice.emit)
            card.powerToggled.connect(self._toggle_device_power)
            self.grid.addWidget(card, idx // cols, idx % cols)

    def _toggle_device_power(self, device_id: str, power: bool) -> None:
        self.backend.set_power(device_id, power)
        self.refresh()
