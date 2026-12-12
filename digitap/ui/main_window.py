"""Main Desktop Window for Havells DigiTap."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..backend import DigiTapBackend
from .add_device_view import AddDeviceView
from .home_view import HomeView
from .light_control_view import LightControlView
from .login_view import LoginView
from .me_view import MeView
from .scene_view import SceneView
from .theme import APP_STYLESHEET, HAVELLS_RED, TEXT_MUTED, TEXT_SECONDARY


class MainWindow(QMainWindow):
    """Top-level desktop shell for Havells DigiTap."""

    backendUpdated = pyqtSignal()

    def __init__(self, backend: DigiTapBackend | None = None) -> None:
        super().__init__()
        self.backend = backend or DigiTapBackend()
        self.setWindowTitle("Havells DigiTap Desktop")
        self.resize(1120, 740)
        self.setMinimumSize(900, 620)
        self.setStyleSheet(APP_STYLESHEET)

        self.backendUpdated.connect(self._refresh_all_views)
        self.backend.add_listener(lambda: self.backendUpdated.emit())

        self.root_stack = QStackedWidget()
        self.setCentralWidget(self.root_stack)

        # Page 0: Email Login & Connection Screen
        self.login_view = LoginView(self.backend)
        self.login_view.loginSucceeded.connect(self._on_login_success)
        self.root_stack.addWidget(self.login_view)

        # Page 1: Authenticated Desktop Shell
        self.shell_widget = QWidget()
        self._build_shell()
        self.root_stack.addWidget(self.shell_widget)

        # 1-second tick for countdown timers & scheduled automations
        self._ticker = QTimer(self)
        self._ticker.setInterval(1000)
        self._ticker.timeout.connect(self._on_tick)
        self._ticker.start()

        if self.backend.store.session.logged_in:
            self.backend.restore_saved_connections()
            self._enter_shell()
        else:
            self.root_stack.setCurrentWidget(self.login_view)

    def _build_shell(self) -> None:
        shell_lay = QHBoxLayout(self.shell_widget)
        shell_lay.setContentsMargins(0, 0, 0, 0)
        shell_lay.setSpacing(0)

        # Left Navigation Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(16, 22, 16, 20)
        sb.setSpacing(8)

        brand = QLabel("Havells DigiTap")
        brand.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        brand.setStyleSheet(f"color: {HAVELLS_RED}; padding: 4px 8px;")
        sb.addWidget(brand)

        sub = QLabel("Smart Light Desktop")
        sub.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px; padding: 0 8px 14px 8px;")
        sb.addWidget(sub)

        self._nav_buttons: dict[str, QPushButton] = {}
        nav_items = [
            ("home", "🏠   Home"),
            ("scene", "⚡   Scene"),
            ("add", "➕   Add Device"),
            ("me", "👤   Me"),
        ]
        for key, text in nav_items:
            btn = QPushButton(text)
            btn.setObjectName("NavBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, k=key: self.navigate(k))
            self._nav_buttons[key] = btn
            sb.addWidget(btn)

        sb.addStretch(1)

        self.session_chip = QLabel("")
        self.session_chip.setWordWrap(True)
        self.session_chip.setStyleSheet(
            f"background: #F4F5F7; color: {TEXT_SECONDARY}; border-radius: 12px; "
            "padding: 10px 12px; font-size: 11px;"
        )
        sb.addWidget(self.session_chip)

        shell_lay.addWidget(sidebar)

        # Main Page Stack
        self.page_stack = QStackedWidget()
        self.home_view = HomeView(self.backend)
        self.home_view.openDevice.connect(self._open_device_control)
        self.home_view.openAddDevice.connect(lambda: self.navigate("add"))
        self.home_view.openCreateScene.connect(self._open_create_scene)
        self.home_view.openAccountLink.connect(self._open_account_link)

        self.scene_view = SceneView(self.backend)

        self.add_view = AddDeviceView(self.backend)
        self.add_view.deviceAdded.connect(lambda: self.navigate("home"))
        self.add_view.backRequested.connect(lambda: self.navigate("home"))

        self.me_view = MeView(self.backend)
        self.me_view.loggedOut.connect(self._on_logout)

        self.control_view = LightControlView(self.backend)
        self.control_view.backRequested.connect(lambda: self.navigate("home"))

        self.page_stack.addWidget(self.home_view)      # 0
        self.page_stack.addWidget(self.scene_view)     # 1
        self.page_stack.addWidget(self.add_view)       # 2
        self.page_stack.addWidget(self.me_view)        # 3
        self.page_stack.addWidget(self.control_view)   # 4

        shell_lay.addWidget(self.page_stack, 1)

    def _on_login_success(self) -> None:
        self._enter_shell()

    def _enter_shell(self) -> None:
        self.root_stack.setCurrentWidget(self.shell_widget)
        self.navigate("home")
        self._refresh_all_views()

    def _on_logout(self) -> None:
        self.root_stack.setCurrentWidget(self.login_view)

    def navigate(self, key: str) -> None:
        mapping = {
            "home": 0,
            "scene": 1,
            "add": 2,
            "me": 3,
        }
        idx = mapping.get(key, 0)
        self.page_stack.setCurrentIndex(idx)
        for k, btn in self._nav_buttons.items():
            btn.setProperty("active", k == key)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        if key == "add":
            self.add_view.start_scan()
        self._refresh_all_views()

    def _open_device_control(self, device_id: str) -> None:
        self.control_view.load_device(device_id)
        self.page_stack.setCurrentIndex(4)

    def _open_create_scene(self) -> None:
        self.navigate("scene")
        self.scene_view.open_create_dialog("tap_to_run")

    def _open_account_link(self) -> None:
        self.navigate("me")
        self.me_view.open_link_dialog()

    def _on_tick(self) -> None:
        events = self.backend.tick_timers_and_automations()
        if events:
            self._refresh_all_views()

    def _refresh_all_views(self) -> None:
        sess = self.backend.store.session
        self.session_chip.setText(
            f"Signed in:\n{sess.email or 'Guest'}\nRegion: {sess.region} ({sess.connection_mode})"
        )
        self.home_view.refresh()
        self.scene_view.refresh()
        self.me_view.refresh()
        if self.page_stack.currentIndex() == 4:
            self.control_view.refresh()
