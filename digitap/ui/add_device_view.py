"""Add Device View matching DigiTap Android Screenshot 5 + real LAN scan."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..backend import DigiTapBackend
from ..models import DEVICE_CATALOG
from .theme import ACTIVE_BLUE, ACTIVE_GREEN, HAVELLS_RED, TEXT_MUTED, TEXT_SECONDARY
from .widgets import RadarWidget


class _LanScanWorker(QThread):
    finished_scan = pyqtSignal(list)

    def __init__(self, backend: DigiTapBackend) -> None:
        super().__init__()
        self.backend = backend

    def run(self) -> None:
        results = self.backend.scan_local_network()
        self.finished_scan.emit(results)


class _PairDeviceDialog(QDialog):
    """Dialog to add a Havells smart light (Real Local Wi-Fi or Virtual/Room)."""

    def __init__(
        self,
        brand: str,
        model_name: str,
        category: str,
        prefill_id: str = "",
        prefill_ip: str = "",
        prefill_ver: str = "3.3",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Add {brand} — {model_name}")
        self.setMinimumWidth(420)
        lay = QFormLayout(self)
        lay.setSpacing(10)

        self.name_edit = QLineEdit(model_name)
        self.room_combo = QComboBox()
        self.room_combo.setEditable(True)
        self.room_combo.addItems(["Bedroom", "Living Room", "Kitchen", "Study", "Balcony", "All Devices"])

        self.id_edit = QLineEdit(prefill_id)
        self.id_edit.setPlaceholderText("Optional for demo; required for real Wi-Fi LAN control")
        self.ip_edit = QLineEdit(prefill_ip)
        self.ip_edit.setPlaceholderText("e.g. 192.168.1.45")
        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("16-char Local Key (optional for demo)")
        self.ver_combo = QComboBox()
        self.ver_combo.addItems(["3.3", "3.4", "3.5", "3.1", "3.2"])
        idx = self.ver_combo.findText(prefill_ver)
        if idx >= 0:
            self.ver_combo.setCurrentIndex(idx)

        info = QLabel(
            "Tip: Put your Havells bulb in pairing mode (toggle switch OFF/ON 3 times until blinking fast) "
            "and pair in mobile DigiTap or enter its Local Key & IP below."
        )
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")

        lay.addRow(info)
        lay.addRow("Light Name:", self.name_edit)
        lay.addRow("Room:", self.room_combo)
        lay.addRow("Device ID:", self.id_edit)
        lay.addRow("Local IP:", self.ip_edit)
        lay.addRow("Local Key:", self.key_edit)
        lay.addRow("Protocol:", self.ver_combo)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addRow(btns)


class AddDeviceView(QWidget):
    """Add Device radar scanner & brand catalog."""

    deviceAdded = pyqtSignal()
    backRequested = pyqtSignal()

    def __init__(self, backend: DigiTapBackend, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.backend = backend
        self._scan_worker: _LanScanWorker | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(18)

        # Header
        top = QHBoxLayout()
        back = QPushButton("‹   Back")
        back.setObjectName("SecondaryBtn")
        back.clicked.connect(self.backRequested.emit)
        top.addWidget(back)

        title = QLabel("Add Device")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        top.addWidget(title)
        top.addStretch(1)

        scan_btn = QPushButton("🔍  Scan Wi-Fi Network")
        scan_btn.setObjectName("PrimaryBlue")
        scan_btn.clicked.connect(self.start_scan)
        top.addWidget(scan_btn)
        root.addLayout(top)

        # Top Radar Card (matching Screenshot 5)
        radar_card = QFrame()
        radar_card.setObjectName("Card")
        rl = QHBoxLayout(radar_card)
        rl.setContentsMargins(24, 16, 24, 16)
        rl.setSpacing(24)

        self.radar = RadarWidget()
        rl.addWidget(self.radar)

        r_right = QVBoxLayout()
        self.scan_heading = QLabel("Searching for nearby devices...")
        self.scan_heading.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        r_right.addWidget(self.scan_heading)

        sub = QLabel(
            "Make sure your Havells smart light is powered on and connected to the same Wi-Fi network (or in pairing mode)."
        )
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color: {TEXT_SECONDARY};")
        r_right.addWidget(sub)

        self.found_list = QListWidget()
        self.found_list.setMaximumHeight(95)
        self.found_list.setStyleSheet(
            "QListWidget { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 4px; }"
        )
        self.found_list.itemDoubleClicked.connect(self._on_found_clicked)
        r_right.addWidget(self.found_list)
        rl.addLayout(r_right, 1)
        root.addWidget(radar_card)

        # Add Manually Section (matching Screenshot 5: Havells, LLOYD, Crabtree, Standard)
        man_lbl = QLabel("Add Manually")
        man_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        root.addWidget(man_lbl)

        catalog_row = QHBoxLayout()
        catalog_row.setSpacing(16)

        self.brand_list = QListWidget()
        self.brand_list.setFixedWidth(160)
        self.brand_list.setStyleSheet(
            "QListWidget { background: #FFFFFF; border: 1px solid #E6E8EE; border-radius: 14px; padding: 6px; }"
            "QListWidget::item { padding: 12px; border-radius: 10px; font-weight: 600; color: #6B7280; }"
            f"QListWidget::item:selected {{ background: #FDF0F1; color: {HAVELLS_RED}; }}"
        )
        for brand in DEVICE_CATALOG.keys():
            self.brand_list.addItem(brand)
        self.brand_list.setCurrentRow(0)
        self.brand_list.currentTextChanged.connect(self._populate_models)
        catalog_row.addWidget(self.brand_list)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.models_host = QWidget()
        self.models_grid = QGridLayout(self.models_host)
        self.models_grid.setSpacing(12)
        self.models_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.models_host)
        catalog_row.addWidget(scroll, 1)

        root.addLayout(catalog_row, 1)
        self._populate_models("Havells")

    def start_scan(self) -> None:
        if self._scan_worker and self._scan_worker.isRunning():
            return
        self.found_list.clear()
        self.scan_heading.setText("Searching for nearby devices on Wi-Fi...")
        self.radar.start()
        self._scan_worker = _LanScanWorker(self.backend)
        self._scan_worker.finished_scan.connect(self._on_scan_done)
        self._scan_worker.start()

    def _on_scan_done(self, results: list) -> None:
        self.radar.stop()
        if not results:
            self.scan_heading.setText("No unlinked local UDP beacons detected — pick a model below or link via QR.")
            item = QListWidgetItem("No LAN devices answered UDP scan. Click a Havells model below to add manually.")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.found_list.addItem(item)
            return

        self.scan_heading.setText(f"Found {len(results)} device(s) on your Wi-Fi! Double-click to add:")
        for entry in results:
            label = f"IP: {entry['ip']}  |  ID: {entry['id']}  |  Protocol v{entry['version']}"
            it = QListWidgetItem(label)
            it.setData(Qt.ItemDataRole.UserRole, entry)
            self.found_list.addItem(it)

    def _on_found_clicked(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(data, dict):
            return
        self._open_pair_dialog(
            "Havells",
            "Havells Smart Light",
            "dj",
            prefill_id=data.get("id", ""),
            prefill_ip=data.get("ip", ""),
            prefill_ver=data.get("version", "3.3"),
        )

    def _populate_models(self, brand: str) -> None:
        while self.models_grid.count():
            it = self.models_grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        items = DEVICE_CATALOG.get(brand, [])
        for idx, info in enumerate(items):
            card = QFrame()
            card.setObjectName("Card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 14, 16, 14)
            cl.setSpacing(6)

            icon = QLabel("💡" if info["category"] in ("dj", "dd") else "🔌")
            icon.setFont(QFont("Segoe UI Emoji", 24))
            cl.addWidget(icon)

            name_lbl = QLabel(info["name"])
            name_lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
            name_lbl.setWordWrap(True)
            cl.addWidget(name_lbl)

            sub = QLabel(info["model"])
            sub.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px;")
            sub.setWordWrap(True)
            cl.addWidget(sub)

            add_btn = QPushButton("Add / Pair")
            add_btn.setObjectName("PrimaryRed")
            add_btn.clicked.connect(
                lambda _c=False, b=brand, n=info["name"], c=info["category"]: self._open_pair_dialog(b, n, c)
            )
            cl.addWidget(add_btn)
            self.models_grid.addWidget(card, idx // 3, idx % 3)

    def _open_pair_dialog(
        self,
        brand: str,
        model_name: str,
        category: str,
        prefill_id: str = "",
        prefill_ip: str = "",
        prefill_ver: str = "3.3",
    ) -> None:
        dlg = _PairDeviceDialog(brand, model_name, category, prefill_id, prefill_ip, prefill_ver, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.backend.add_device(
                name=dlg.name_edit.text(),
                room=dlg.room_combo.currentText(),
                brand=brand,
                model=model_name,
                category=category,
                device_id=dlg.id_edit.text(),
                ip=dlg.ip_edit.text(),
                local_key=dlg.key_edit.text(),
                protocol_version=dlg.ver_combo.currentText(),
            )
            self.deviceAdded.emit()
