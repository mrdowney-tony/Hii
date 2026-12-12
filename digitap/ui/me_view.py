"""Me / Account & Security / Settings View matching DigiTap Screenshots 8-11."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..backend import DigiTapBackend
from .theme import ACTIVE_BLUE, ACTIVE_GREEN, HAVELLS_RED, TEXT_MUTED, TEXT_SECONDARY
from .widgets import ToggleSwitch


class _LinkAccountDialog(QDialog):
    """Modal dialog to link DigiTap QR (User Code) or Tuya Cloud OpenAPI from Account & Security."""

    def __init__(self, backend: DigiTapBackend, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.backend = backend
        self.setWindowTitle("Link Real Havells Smart Lights")
        self.setMinimumWidth(460)
        self._qr_token = ""
        self._timer = QTimer(self)
        self._timer.setInterval(2500)
        self._timer.timeout.connect(self._poll)

        lay = QVBoxLayout(self)
        lay.setSpacing(12)

        # QR Link Box
        qr_box = QFrame()
        qr_box.setObjectName("Card")
        ql = QVBoxLayout(qr_box)
        ql.addWidget(QLabel("Option A: DigiTap App QR Link (Recommended)"))
        self.uc_edit = QLineEdit(backend.store.session.user_code)
        self.uc_edit.setPlaceholderText("User Code from DigiTap -> Account & Security -> User Code")
        ql.addWidget(self.uc_edit)

        self.gen_btn = QPushButton("Generate QR Code")
        self.gen_btn.setObjectName("PrimaryBlue")
        self.gen_btn.clicked.connect(self._gen_qr)
        ql.addWidget(self.gen_btn)

        self.qr_img = QLabel("QR will appear here")
        self.qr_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_img.setFixedHeight(170)
        ql.addWidget(self.qr_img)

        self.qr_msg = QLabel("")
        self.qr_msg.setWordWrap(True)
        ql.addWidget(self.qr_msg)
        lay.addWidget(qr_box)

        # Cloud API Box
        cloud_box = QFrame()
        cloud_box.setObjectName("Card")
        cl = QFormLayout(cloud_box)
        self.reg_combo = QComboBox()
        self.reg_combo.addItems(["India", "United States", "Europe", "China"])
        self.aid_edit = QLineEdit(backend.store.session.cloud_access_id)
        self.asec_edit = QLineEdit(backend.store.session.cloud_access_secret)
        self.asec_edit.setEchoMode(QLineEdit.EchoMode.Password)
        cbtn = QPushButton("Connect Tuya Cloud OpenAPI")
        cbtn.setObjectName("PrimaryRed")
        cbtn.clicked.connect(self._connect_cloud)
        cl.addRow(QLabel("Option B: Tuya IoT Cloud OpenAPI"))
        cl.addRow("Region:", self.reg_combo)
        cl.addRow("Access ID:", self.aid_edit)
        cl.addRow("Access Secret:", self.asec_edit)
        cl.addRow(cbtn)
        lay.addWidget(cloud_box)

    def _gen_qr(self) -> None:
        ok, token, png, err = self.backend.start_qr_login(self.uc_edit.text())
        if not ok:
            self.qr_msg.setText(err)
            return
        self._qr_token = token
        pix = QPixmap()
        pix.loadFromData(png)
        self.qr_img.setPixmap(pix.scaled(160, 160, Qt.AspectRatioMode.KeepAspectRatio))
        self.qr_msg.setText("Scan with Havells DigiTap app (+ -> Scan)...")
        self._timer.start()

    def _poll(self) -> None:
        ok, msg = self.backend.poll_qr_login(self._qr_token, self.uc_edit.text())
        if ok:
            self._timer.stop()
            QMessageBox.information(self, "Linked", msg)
            self.accept()
        else:
            self.qr_msg.setText(msg)

    def _connect_cloud(self) -> None:
        ok, msg = self.backend.connect_tuya_cloud(
            self.reg_combo.currentText(), self.aid_edit.text(), self.asec_edit.text()
        )
        if ok:
            QMessageBox.information(self, "Cloud Connected", msg)
            self.accept()
        else:
            QMessageBox.warning(self, "Cloud Error", msg)

    def closeEvent(self, event) -> None:
        self._timer.stop()
        super().closeEvent(event)


class MeView(QWidget):
    """Profile, Account & Security, Settings, and Network Diagnostics."""

    loggedOut = pyqtSignal()

    def __init__(self, backend: DigiTapBackend, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.backend = backend
        self._build_ui()

    def _build_ui(self) -> None:
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        root_outer = QVBoxLayout(self)
        root_outer.setContentsMargins(0, 0, 0, 0)
        root_outer.addWidget(scroll)

        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(28, 24, 28, 28)
        lay.setSpacing(18)
        scroll.setWidget(host)

        # Profile Header Card
        prof = QFrame()
        prof.setObjectName("Card")
        pl = QHBoxLayout(prof)
        pl.setContentsMargins(22, 18, 22, 18)
        pl.setSpacing(16)

        avatar = QLabel("👤")
        avatar.setFixedSize(56, 56)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("background: #FDF0F1; border-radius: 28px; font-size: 26px;")
        pl.addWidget(avatar)

        pcol = QVBoxLayout()
        self.email_lbl = QLabel("Not signed in")
        self.email_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        pcol.addWidget(self.email_lbl)

        self.region_lbl = QLabel("Region: India  •  Mode: Demo")
        self.region_lbl.setStyleSheet(f"color: {TEXT_SECONDARY};")
        pcol.addWidget(self.region_lbl)
        pl.addLayout(pcol, 1)

        link_btn = QPushButton("🔗  Link Real Havells Account")
        link_btn.setObjectName("PrimaryBlue")
        link_btn.clicked.connect(self.open_link_dialog)
        pl.addWidget(link_btn)
        lay.addWidget(prof)

        # Service Center (matching Screenshot 8)
        svc = QFrame()
        svc.setObjectName("Card")
        sl = QVBoxLayout(svc)
        sl.setContentsMargins(20, 16, 20, 16)
        sl.setSpacing(10)
        sh = QLabel("Service Center")
        sh.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        sl.addWidget(sh)

        srow = QHBoxLayout()
        alexa = QPushButton("🔵  Alexa Voice Link Info")
        alexa.setObjectName("SecondaryBtn")
        alexa.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "Amazon Alexa",
                "In Amazon Alexa app, search for the 'Havells DigiTap' skill and sign in with your DigiTap email.",
            )
        )
        ghome = QPushButton("🌈  Google Home Link Info")
        ghome.setObjectName("SecondaryBtn")
        ghome.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "Google Home",
                "In Google Home app -> Devices -> Works with Google, link 'Havells DigiTap' using your email.",
            )
        )
        srow.addWidget(alexa)
        srow.addWidget(ghome)
        sl.addLayout(srow)
        lay.addWidget(svc)

        # Account & Security Card (matching Screenshot 10)
        acc = QFrame()
        acc.setObjectName("Card")
        al = QVBoxLayout(acc)
        al.setContentsMargins(20, 16, 20, 16)
        al.setSpacing(10)
        ah = QLabel("Account and Security")
        ah.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        al.addWidget(ah)

        self.acc_region_val = QLabel("India")
        self.acc_email_val = QLabel("Linked")
        self.acc_code_val = QLabel("Not set")

        al.addLayout(self._kv_row("Region", self.acc_region_val))
        al.addLayout(self._kv_row("Email Address", self.acc_email_val, action_text="Change", cb=self._change_email))
        al.addLayout(self._kv_row("User Code", self.acc_code_val, action_text="Edit", cb=self._edit_user_code))
        lay.addWidget(acc)

        # Settings Card (matching Screenshot 9 & 11)
        sett = QFrame()
        sett.setObjectName("Card")
        stl = QVBoxLayout(sett)
        stl.setContentsMargins(20, 16, 20, 16)
        stl.setSpacing(12)
        sth = QLabel("Settings")
        sth.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        stl.addWidget(sth)

        tone_row = QHBoxLayout()
        tone_row.addWidget(QLabel("Touch Tone on Panel"), 1)
        self.tone_sw = ToggleSwitch(self.backend.store.settings.touch_tone, active_color=ACTIVE_GREEN)
        self.tone_sw.toggled.connect(self._toggle_tone)
        tone_row.addWidget(self.tone_sw)
        stl.addLayout(tone_row)

        unit_row = QHBoxLayout()
        unit_row.addWidget(QLabel("Temperature Unit"), 1)
        self.unit_combo = QComboBox()
        self.unit_combo.addItems(["°C", "°F"])
        self.unit_combo.setCurrentIndex(0 if self.backend.store.settings.temperature_unit == "C" else 1)
        self.unit_combo.currentIndexChanged.connect(self._change_temp_unit)
        unit_row.addWidget(self.unit_combo)
        stl.addLayout(unit_row)

        diag_row = QHBoxLayout()
        diag_btn = QPushButton("🩺  Network Diagnosis")
        diag_btn.setObjectName("SecondaryBtn")
        diag_btn.clicked.connect(self._run_diagnosis)
        cache_btn = QPushButton("🧹  Clear Cache")
        cache_btn.setObjectName("SecondaryBtn")
        cache_btn.clicked.connect(self._clear_cache)
        about_btn = QPushButton("ℹ  About")
        about_btn.setObjectName("SecondaryBtn")
        about_btn.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "About DigiTap Desktop",
                f"Havells DigiTap Desktop v{__version__}\nBuilt with PyQt6, tuya-device-sharing-sdk & tinytuya.",
            )
        )
        diag_row.addWidget(diag_btn)
        diag_row.addWidget(cache_btn)
        diag_row.addWidget(about_btn)
        stl.addLayout(diag_row)
        lay.addWidget(sett)

        # Log Out Button (matching Screenshot 11)
        logout_btn = QPushButton("Log Out")
        logout_btn.setMinimumHeight(44)
        logout_btn.setStyleSheet(
            f"QPushButton {{ background: #FFFFFF; color: {HAVELLS_RED}; border: 1px solid #F3D1D3; "
            "border-radius: 14px; font-weight: 700; font-size: 14px; }}"
            "QPushButton:hover { background: #FDF0F1; }"
        )
        logout_btn.clicked.connect(self._logout)
        lay.addWidget(logout_btn)
        lay.addStretch(1)

        self.refresh()

    def _kv_row(self, key: str, val_lbl: QLabel, action_text: str = "", cb=None) -> QHBoxLayout:
        row = QHBoxLayout()
        k = QLabel(key)
        k.setStyleSheet("font-weight: 600;")
        row.addWidget(k, 1)
        val_lbl.setStyleSheet(f"color: {TEXT_SECONDARY};")
        row.addWidget(val_lbl)
        if action_text and cb:
            b = QPushButton(action_text)
            b.setObjectName("SecondaryBtn")
            b.clicked.connect(cb)
            row.addWidget(b)
        return row

    def open_link_dialog(self) -> None:
        dlg = _LinkAccountDialog(self.backend, self)
        dlg.exec()
        self.refresh()

    def _change_email(self) -> None:
        text, ok = QInputDialog.getText(self, "Update Email", "Email Address:", text=self.backend.store.session.email)
        if ok and text.strip():
            success, msg = self.backend.login_with_email(
                text, self.backend.store.session.region, self.backend.store.session.user_code
            )
            if not success:
                QMessageBox.warning(self, "Invalid Email", msg)
            self.refresh()

    def _edit_user_code(self) -> None:
        text, ok = QInputDialog.getText(
            self, "Edit DigiTap User Code", "User Code:", text=self.backend.store.session.user_code
        )
        if ok:
            self.backend.store.session.user_code = text.strip()
            self.backend.store.save()
            self.refresh()

    def _toggle_tone(self, val: bool) -> None:
        self.backend.store.settings.touch_tone = val
        self.backend.store.save()

    def _change_temp_unit(self, idx: int) -> None:
        self.backend.store.settings.temperature_unit = "C" if idx == 0 else "F"
        self.backend.store.save()

    def _run_diagnosis(self) -> None:
        res = self.backend.run_network_diagnosis()
        QMessageBox.information(
            self,
            "Network Diagnosis",
            f"Local Wi-Fi IP: {res['lan_ip']}\n"
            f"Tuya/DigiTap Cloud Reachable: {'Yes' if res['cloud_reachable'] else 'No'}\n"
            f"Active Mode: {res['connection_mode']}\n"
            f"Devices: {res['online_count']}/{res['device_count']} online\n"
            f"TinyTuya Ready: {'Yes' if res['tinytuya_ready'] else 'No'}\n"
            f"Tuya Sharing SDK Ready: {'Yes' if res['tuya_sharing_ready'] else 'No'}",
        )

    def _clear_cache(self) -> None:
        freed = self.backend.store.clear_cache()
        QMessageBox.information(self, "Cache Cleared", f"Cleared cached triggers/logs ({freed} bytes freed).")

    def _logout(self) -> None:
        self.backend.logout()
        self.loggedOut.emit()

    def refresh(self) -> None:
        sess = self.backend.store.session
        self.email_lbl.setText(sess.email or "Guest User")
        self.region_lbl.setText(f"Region: {sess.region}  •  Connection: {sess.connection_mode}")
        self.acc_region_val.setText(sess.region)
        self.acc_email_val.setText(f"{sess.email} (Linked)" if sess.email else "Not linked")
        self.acc_code_val.setText(sess.user_code or "Not set")
