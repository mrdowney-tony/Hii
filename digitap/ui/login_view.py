"""Email Login & Havells Smart Light Connection View."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..backend import DigiTapBackend, REGION_TO_COUNTRY_CODE
from .theme import ACTIVE_BLUE, ACTIVE_GREEN, HAVELLS_RED, TEXT_MUTED, TEXT_SECONDARY


class _QrPollWorker(QThread):
    finished_poll = pyqtSignal(bool, str)

    def __init__(self, backend: DigiTapBackend, qr_token: str, user_code: str) -> None:
        super().__init__()
        self.backend = backend
        self.qr_token = qr_token
        self.user_code = user_code

    def run(self) -> None:
        ok, msg = self.backend.poll_qr_login(self.qr_token, self.user_code)
        self.finished_poll.emit(ok, msg)


class LoginView(QWidget):
    """Email login + Havells DigiTap / Tuya connection screen."""

    loginSucceeded = pyqtSignal()

    def __init__(self, backend: DigiTapBackend, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.backend = backend
        self._qr_token = ""
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(2500)
        self._poll_timer.timeout.connect(self._poll_qr)
        self._poll_worker: _QrPollWorker | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QHBoxLayout(self)
        outer.setContentsMargins(40, 32, 40, 32)
        outer.setSpacing(28)

        # Left Brand & Guide Column
        brand_col = QFrame()
        brand_col.setObjectName("Card")
        brand_col.setMaximumWidth(400)
        bl = QVBoxLayout(brand_col)
        bl.setContentsMargins(32, 32, 32, 32)
        bl.setSpacing(14)

        badge = QLabel("HAVELLS  •  DIGITAP DESKTOP")
        badge.setStyleSheet(
            f"background: #FDF0F1; color: {HAVELLS_RED}; font-weight: 700; "
            "font-size: 11px; padding: 6px 12px; border-radius: 12px;"
        )
        badge.setFixedWidth(210)
        bl.addWidget(badge)

        title = QLabel("Control Your Havells\nSmart Lights from PC")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title.setWordWrap(True)
        bl.addWidget(title)

        desc = QLabel(
            "Sign in with your email address just like the DigiTap Android app, "
            "then connect your Havells smart lights via:\n\n"
            "1. DigiTap QR Account Link (User Code)\n"
            "2. Tuya IoT Cloud API (India / Global)\n"
            "3. Local Wi-Fi Scan (Direct LAN Control)\n"
            "4. Virtual Sandbox (Test all controls anytime)"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; line-height: 1.5;")
        bl.addWidget(desc)
        bl.addStretch(1)

        tip = QLabel(
            "Tip: You can find your User Code in DigiTap Android:\n"
            "Me -> Settings -> Account and Security -> User Code"
        )
        tip.setWordWrap(True)
        tip.setStyleSheet(
            "background: #F4F6FA; color: #374151; padding: 12px; "
            "border-radius: 12px; font-size: 12px;"
        )
        bl.addWidget(tip)
        outer.addWidget(brand_col, 2)

        # Right Login + Link Card
        login_card = QFrame()
        login_card.setObjectName("Card")
        ll = QVBoxLayout(login_card)
        ll.setContentsMargins(32, 28, 32, 28)
        ll.setSpacing(16)

        heading = QLabel("Sign In with Email Address")
        heading.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        ll.addWidget(heading)

        # Email + Region row
        form_row = QHBoxLayout()
        form_row.setSpacing(12)

        email_col = QVBoxLayout()
        email_col.addWidget(QLabel("Email Address"))
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("you@example.com")
        self.email_input.setText(self.backend.store.session.email)
        email_col.addWidget(self.email_input)
        form_row.addLayout(email_col, 3)

        reg_col = QVBoxLayout()
        reg_col.addWidget(QLabel("Region"))
        self.region_combo = QComboBox()
        self.region_combo.addItems(list(REGION_TO_COUNTRY_CODE.keys()))
        idx = self.region_combo.findText(self.backend.store.session.region)
        if idx >= 0:
            self.region_combo.setCurrentIndex(idx)
        reg_col.addWidget(self.region_combo)
        form_row.addLayout(reg_col, 1)
        ll.addLayout(form_row)

        pwd_col = QVBoxLayout()
        pwd_col.addWidget(QLabel("App Password (used for your DigiTap profile)"))
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Enter password (optional for QR/LAN)")
        pwd_col.addWidget(self.password_input)
        ll.addLayout(pwd_col)

        # Primary Email Sign-In Button
        self.email_login_btn = QPushButton("Sign In with Email & Open DigiTap")
        self.email_login_btn.setObjectName("PrimaryRed")
        self.email_login_btn.setMinimumHeight(44)
        self.email_login_btn.clicked.connect(self._on_email_login)
        ll.addWidget(self.email_login_btn)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(f"color: {HAVELLS_RED}; font-weight: 600;")
        ll.addWidget(self.status_label)

        # Divider
        div = QLabel("Optional: Link Your Real Havells Lights Now (or later from Home / Me)")
        div.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px; font-weight: 600; margin-top: 4px;")
        ll.addWidget(div)

        # Connection Mode Tabs
        self.conn_tabs = QTabWidget()
        self.conn_tabs.addTab(self._build_qr_tab(), "QR Link (User Code)")
        self.conn_tabs.addTab(self._build_cloud_tab(), "Cloud API Keys")
        self.conn_tabs.addTab(self._build_lan_tab(), "Local Wi-Fi LAN")
        ll.addWidget(self.conn_tabs, 1)

        outer.addWidget(login_card, 3)

    def _build_qr_tab(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 12, 8, 8)
        lay.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(8)
        left.addWidget(QLabel("DigiTap User Code (Account & Security -> User Code)"))
        self.user_code_input = QLineEdit()
        self.user_code_input.setPlaceholderText("e.g. in1709xxxxxxxx")
        self.user_code_input.setText(self.backend.store.session.user_code)
        left.addWidget(self.user_code_input)

        self.gen_qr_btn = QPushButton("Generate Login QR Code")
        self.gen_qr_btn.setObjectName("PrimaryBlue")
        self.gen_qr_btn.clicked.connect(self._on_generate_qr)
        left.addWidget(self.gen_qr_btn)

        self.qr_status = QLabel("Scan the QR code in Havells DigiTap app (+ -> Scan).")
        self.qr_status.setWordWrap(True)
        self.qr_status.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        left.addWidget(self.qr_status)
        left.addStretch(1)
        lay.addLayout(left, 3)

        self.qr_preview = QLabel("QR Preview")
        self.qr_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_preview.setFixedSize(165, 165)
        self.qr_preview.setStyleSheet(
            "background: #F8FAFC; border: 1px dashed #CBD5E1; border-radius: 12px; color: #94A3B8;"
        )
        lay.addWidget(self.qr_preview, 2)
        return w

    def _build_cloud_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 12, 8, 8)
        lay.setSpacing(8)

        row = QHBoxLayout()
        self.cloud_id_input = QLineEdit()
        self.cloud_id_input.setPlaceholderText("Tuya IoT Access ID / Client ID")
        self.cloud_id_input.setText(self.backend.store.session.cloud_access_id)
        self.cloud_secret_input = QLineEdit()
        self.cloud_secret_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.cloud_secret_input.setPlaceholderText("Tuya IoT Access Secret")
        self.cloud_secret_input.setText(self.backend.store.session.cloud_access_secret)
        row.addWidget(self.cloud_id_input)
        row.addWidget(self.cloud_secret_input)
        lay.addLayout(row)

        btn = QPushButton("Connect Tuya Cloud & Import Havells Lights")
        btn.setObjectName("PrimaryBlue")
        btn.clicked.connect(self._on_cloud_connect)
        lay.addWidget(btn)

        note = QLabel(
            "Uses Tuya Cloud OpenAPI (India: openapi.tuyain.com) to import devices and Local Keys automatically."
        )
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        lay.addWidget(note)
        lay.addStretch(1)
        return w

    def _build_lan_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 12, 8, 8)
        lay.setSpacing(10)
        info = QLabel(
            "Sign in with your email above, then open 'Add Device' to automatically scan your Wi-Fi "
            "for Havells/Tuya bulbs or enter a bulb's Device ID, IP, and Local Key."
        )
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {TEXT_SECONDARY};")
        lay.addWidget(info)

        btn = QPushButton("Sign In & Scan Local Wi-Fi")
        btn.setObjectName("SecondaryBtn")
        btn.clicked.connect(self._on_lan_login)
        lay.addWidget(btn)
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------
    def _on_email_login(self) -> None:
        self._poll_timer.stop()
        ok, msg = self.backend.login_with_email(
            email=self.email_input.text(),
            region=self.region_combo.currentText(),
            user_code=self.user_code_input.text(),
            mode=self.backend.store.session.connection_mode or "demo",
        )
        if not ok:
            self.status_label.setStyleSheet(f"color: {HAVELLS_RED}; font-weight: 600;")
            self.status_label.setText(msg)
            return
        self.status_label.setStyleSheet(f"color: {ACTIVE_GREEN}; font-weight: 600;")
        self.status_label.setText(msg)
        self.loginSucceeded.emit()

    def _on_lan_login(self) -> None:
        ok, msg = self.backend.login_with_email(
            email=self.email_input.text(),
            region=self.region_combo.currentText(),
            mode="local_lan",
        )
        if not ok:
            self.status_label.setStyleSheet(f"color: {HAVELLS_RED}; font-weight: 600;")
            self.status_label.setText(msg)
            return
        self.loginSucceeded.emit()

    def _on_generate_qr(self) -> None:
        if self.email_input.text().strip():
            self.backend.login_with_email(
                self.email_input.text(),
                self.region_combo.currentText(),
                self.user_code_input.text(),
                mode="tuya_sharing",
            )
        ok, token, png_bytes, err = self.backend.start_qr_login(self.user_code_input.text())
        if not ok:
            self.qr_status.setStyleSheet(f"color: {HAVELLS_RED}; font-size: 12px;")
            self.qr_status.setText(err)
            return
        self._qr_token = token
        pix = QPixmap()
        pix.loadFromData(png_bytes)
        self.qr_preview.setPixmap(
            pix.scaled(155, 155, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )
        self.qr_status.setStyleSheet(f"color: {ACTIVE_BLUE}; font-size: 12px; font-weight: 600;")
        self.qr_status.setText("Waiting for you to scan QR in Havells DigiTap app...")
        self._poll_timer.start()

    def _poll_qr(self) -> None:
        if not self._qr_token or (self._poll_worker and self._poll_worker.isRunning()):
            return
        self._poll_worker = _QrPollWorker(self.backend, self._qr_token, self.user_code_input.text())
        self._poll_worker.finished_poll.connect(self._on_qr_poll_result)
        self._poll_worker.start()

    def _on_qr_poll_result(self, ok: bool, msg: str) -> None:
        if ok:
            self._poll_timer.stop()
            self.qr_status.setStyleSheet(f"color: {ACTIVE_GREEN}; font-weight: 700;")
            self.qr_status.setText(msg)
            self.loginSucceeded.emit()
        else:
            self.qr_status.setText(f"Waiting for scan... ({msg})")

    def _on_cloud_connect(self) -> None:
        if self.email_input.text().strip():
            ok, msg = self.backend.login_with_email(
                self.email_input.text(),
                self.region_combo.currentText(),
                mode="tuya_cloud",
            )
            if not ok:
                self.status_label.setText(msg)
                return
        ok, msg = self.backend.connect_tuya_cloud(
            self.region_combo.currentText(),
            self.cloud_id_input.text(),
            self.cloud_secret_input.text(),
        )
        if ok:
            self.status_label.setStyleSheet(f"color: {ACTIVE_GREEN}; font-weight: 600;")
            self.status_label.setText(msg)
            self.loginSucceeded.emit()
        else:
            self.status_label.setStyleSheet(f"color: {HAVELLS_RED}; font-weight: 600;")
            self.status_label.setText(msg)
