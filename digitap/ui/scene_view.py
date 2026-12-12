"""Scene View (Tap-to-Run & Automation) matching DigiTap Screenshots 6 & 7."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTime
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from ..backend import DigiTapBackend
from ..models import SceneItem, SceneTask
from .theme import ACTIVE_GREEN, HAVELLS_RED, TEXT_MUTED, TEXT_SECONDARY
from .widgets import ToggleSwitch


class _CreateSceneDialog(QDialog):
    """Dialog to create a Tap-to-Run scene or scheduled Automation."""

    def __init__(self, backend: DigiTapBackend, default_kind: str = "tap_to_run", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.backend = backend
        self.setWindowTitle("Create Scene / Automation")
        self.setMinimumWidth(460)
        lay = QFormLayout(self)
        lay.setSpacing(10)

        self.name_edit = QLineEdit("Evening Glow" if default_kind == "tap_to_run" else "light on")
        self.kind_combo = QComboBox()
        self.kind_combo.addItem("Tap-to-Run (One-Click Scene)", "tap_to_run")
        self.kind_combo.addItem("Automation (Scheduled Time)", "automation")
        if default_kind == "automation":
            self.kind_combo.setCurrentIndex(1)

        self.time_edit = QTimeEdit(QTime(18, 30))
        self.time_edit.setDisplayFormat("HH:mm")

        self.power_chk = QCheckBox("Turn Lights ON (uncheck for All OFF)")
        self.power_chk.setChecked(True)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["white", "colour"])

        self.bright_spin = QSpinBox()
        self.bright_spin.setRange(1, 100)
        self.bright_spin.setValue(84)
        self.bright_spin.setSuffix("%")

        self.temp_spin = QSpinBox()
        self.temp_spin.setRange(0, 100)
        self.temp_spin.setValue(94)
        self.temp_spin.setSuffix("%")

        self.device_list = QListWidget()
        self.device_list.setMaximumHeight(130)
        for dev in backend.store.devices:
            it = QListWidgetItem(f"{dev.name} ({dev.room})")
            it.setData(Qt.ItemDataRole.UserRole, dev.id)
            it.setCheckState(Qt.CheckState.Checked)
            self.device_list.addItem(it)

        lay.addRow("Scene Name:", self.name_edit)
        lay.addRow("Type:", self.kind_combo)
        lay.addRow("Schedule Time:", self.time_edit)
        lay.addRow("Target Action:", self.power_chk)
        lay.addRow("Mode:", self.mode_combo)
        lay.addRow("Brightness:", self.bright_spin)
        lay.addRow("White Temp:", self.temp_spin)
        lay.addRow("Lights Included:", self.device_list)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addRow(btns)

    def build_scene(self) -> SceneItem:
        tasks: list[SceneTask] = []
        for i in range(self.device_list.count()):
            it = self.device_list.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                dev_id = it.data(Qt.ItemDataRole.UserRole)
                dev = self.backend.get_device(dev_id)
                if dev:
                    tasks.append(
                        SceneTask(
                            device_id=dev.id,
                            device_name=dev.name,
                            power=self.power_chk.isChecked(),
                            mode=self.mode_combo.currentText(),  # type: ignore[arg-type]
                            brightness=self.bright_spin.value(),
                            color_temp=self.temp_spin.value(),
                        )
                    )
        return SceneItem(
            name=self.name_edit.text().strip() or "New Scene",
            kind=self.kind_combo.currentData(),
            enabled=True,
            schedule_time=self.time_edit.time().toString("HH:mm"),
            tasks=tasks,
        )


class SceneView(QWidget):
    """Scene management: Tap-to-Run and Scheduled Automation."""

    def __init__(self, backend: DigiTapBackend, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.backend = backend
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Scenes & Automation")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        header.addWidget(title, 1)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Filter All", "Enabled Only"])
        self.filter_combo.currentIndexChanged.connect(self.refresh)
        header.addWidget(self.filter_combo)

        self.add_btn = QPushButton("+  Create")
        self.add_btn.setObjectName("PrimaryRed")
        self.add_btn.clicked.connect(lambda: self.open_create_dialog())
        header.addWidget(self.add_btn)
        root.addLayout(header)

        self.tabs = QTabWidget()
        self.tap_host = QWidget()
        self.tap_layout = QVBoxLayout(self.tap_host)
        self.tap_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.tap_layout.setSpacing(12)

        self.auto_host = QWidget()
        self.auto_layout = QVBoxLayout(self.auto_host)
        self.auto_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.auto_layout.setSpacing(12)

        tap_scroll = QScrollArea()
        tap_scroll.setWidgetResizable(True)
        tap_scroll.setWidget(self.tap_host)

        auto_scroll = QScrollArea()
        auto_scroll.setWidgetResizable(True)
        auto_scroll.setWidget(self.auto_host)

        self.tabs.addTab(tap_scroll, "Tap-to-Run")
        self.tabs.addTab(auto_scroll, "Automation")
        root.addWidget(self.tabs, 1)

        self.status_banner = QLabel("")
        self.status_banner.setStyleSheet(f"color: {ACTIVE_GREEN}; font-weight: 600;")
        root.addWidget(self.status_banner)

        self.refresh()

    def open_create_dialog(self, kind: str | None = None) -> None:
        default_kind = kind or ("automation" if self.tabs.currentIndex() == 1 else "tap_to_run")
        dlg = _CreateSceneDialog(self.backend, default_kind=default_kind, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.backend.add_scene(dlg.build_scene())
            self.refresh()

    def refresh(self) -> None:
        self._clear_layout(self.tap_layout)
        self._clear_layout(self.auto_layout)

        only_enabled = self.filter_combo.currentIndex() == 1
        scenes = [s for s in self.backend.store.scenes if not only_enabled or s.enabled]

        tap_items = [s for s in scenes if s.kind == "tap_to_run"]
        auto_items = [s for s in scenes if s.kind == "automation"]

        if not tap_items:
            self._build_empty_state(self.tap_layout, 'No "Tap-To-Run"', "tap_to_run")
        else:
            for sc in tap_items:
                self.tap_layout.addWidget(self._make_scene_card(sc))

        if not auto_items:
            self._build_empty_state(self.auto_layout, 'No "Automation"', "automation")
        else:
            for sc in auto_items:
                self.auto_layout.addWidget(self._make_scene_card(sc))

    def _build_empty_state(self, layout: QVBoxLayout, title_text: str, kind: str) -> None:
        box = QFrame()
        box.setObjectName("Card")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(32, 42, 32, 42)
        bl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bl.setSpacing(10)

        t = QLabel(title_text)
        t.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bl.addWidget(t)

        sub = QLabel("Create a task and tap it to run. This enables easy control of your smart devices.")
        sub.setStyleSheet(f"color: {TEXT_SECONDARY};")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bl.addWidget(sub)

        btn = QPushButton("Create")
        btn.setObjectName("PrimaryRed")
        btn.setFixedWidth(160)
        btn.clicked.connect(lambda: self.open_create_dialog(kind))
        bl.addWidget(btn, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(box)

    def _make_scene_card(self, sc: SceneItem) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 16, 20, 16)
        cl.setSpacing(10)

        top = QHBoxLayout()
        left = QVBoxLayout()
        name_lbl = QLabel(sc.name)
        name_lbl.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        left.addWidget(name_lbl)

        task_txt = f"{len(sc.tasks)} task(s)"
        if sc.kind == "automation":
            task_txt += f"  •  Scheduled daily at {sc.schedule_time}"
        sub = QLabel(task_txt)
        sub.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        left.addWidget(sub)
        top.addLayout(left, 1)

        run_btn = QPushButton("▶  Run Now")
        run_btn.setObjectName("SecondaryBtn")
        run_btn.clicked.connect(lambda _c=False, sid=sc.id, sname=sc.name: self._run_scene(sid, sname))
        top.addWidget(run_btn)

        del_btn = QPushButton("🗑")
        del_btn.setObjectName("SecondaryBtn")
        del_btn.setFixedWidth(38)
        del_btn.clicked.connect(lambda _c=False, sid=sc.id: self._delete_scene(sid))
        top.addWidget(del_btn)
        cl.addLayout(top)

        bottom = QHBoxLayout()
        badge = QLabel("🕒  ->  " + "  ".join(f"💡 {t.device_name}" for t in sc.tasks[:4]) if sc.tasks else "Cloud Scene")
        badge.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        bottom.addWidget(badge, 1)

        if sc.kind == "automation":
            sw = ToggleSwitch(checked=sc.enabled, active_color=ACTIVE_GREEN, width=52, height=28)
            sw.toggled.connect(lambda val, sid=sc.id: self._toggle_auto(sid, val))
            bottom.addWidget(sw)

        cl.addLayout(bottom)
        return card

    def _run_scene(self, scene_id: str, name: str) -> None:
        count = self.backend.run_scene(scene_id)
        self.status_banner.setText(f"Executed '{name}' across {count} light(s).")

    def _delete_scene(self, scene_id: str) -> None:
        self.backend.delete_scene(scene_id)
        self.refresh()

    def _toggle_auto(self, scene_id: str, enabled: bool) -> None:
        self.backend.toggle_scene_enabled(scene_id, enabled)

    @staticmethod
    def _clear_layout(lay: QVBoxLayout) -> None:
        while lay.count():
            it = lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
