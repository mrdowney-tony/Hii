"""Design tokens and QSS stylesheets matching Havells DigiTap mobile & desktop UI."""

HAVELLS_RED = "#D91B24"
HAVELLS_RED_HOVER = "#B8141C"
ACTIVE_BLUE = "#1677FF"
ACTIVE_GREEN = "#00B578"
LIGHT_BG = "#F4F5F7"
CARD_BG = "#FFFFFF"
BORDER_LIGHT = "#E6E8EE"
TEXT_PRIMARY = "#191C24"
TEXT_SECONDARY = "#6B7280"
TEXT_MUTED = "#9CA3AF"

STUDIO_BG = "#11121D"
STUDIO_CARD = "#1D1F2E"
STUDIO_SURFACE = "#272A3D"
STUDIO_TEXT = "#F8FAFC"
STUDIO_MUTED = "#94A3B8"


APP_STYLESHEET = f"""
QWidget {{
    font-family: "Segoe UI", "Inter", Arial, sans-serif;
    color: {TEXT_PRIMARY};
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background-color: {LIGHT_BG};
}}

QFrame#Sidebar {{
    background-color: {CARD_BG};
    border-right: 1px solid {BORDER_LIGHT};
}}

QFrame#TopBar {{
    background-color: {CARD_BG};
    border-bottom: 1px solid {BORDER_LIGHT};
}}

QFrame#Card {{
    background-color: {CARD_BG};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 16px;
}}

QFrame#Card:hover {{
    border: 1px solid #CFD5E2;
}}

QFrame#StudioRoot {{
    background-color: {STUDIO_BG};
    color: {STUDIO_TEXT};
}}

QFrame#StudioPanel {{
    background-color: {STUDIO_CARD};
    border-radius: 20px;
}}

QFrame#StudioBottomNav {{
    background-color: {STUDIO_SURFACE};
    border-radius: 18px;
}}

QPushButton#NavBtn {{
    text-align: left;
    padding: 11px 16px;
    border: none;
    border-radius: 12px;
    font-size: 14px;
    font-weight: 600;
    color: {TEXT_SECONDARY};
    background: transparent;
}}

QPushButton#NavBtn:hover {{
    background-color: #F2F4F8;
    color: {TEXT_PRIMARY};
}}

QPushButton#NavBtn[active="true"] {{
    background-color: #FDF0F1;
    color: {HAVELLS_RED};
}}

QPushButton#PrimaryRed {{
    background-color: {HAVELLS_RED};
    color: #FFFFFF;
    border: none;
    border-radius: 12px;
    padding: 10px 18px;
    font-weight: 600;
    font-size: 13px;
}}

QPushButton#PrimaryRed:hover {{
    background-color: {HAVELLS_RED_HOVER};
}}

QPushButton#PrimaryBlue {{
    background-color: {ACTIVE_BLUE};
    color: #FFFFFF;
    border: none;
    border-radius: 12px;
    padding: 10px 18px;
    font-weight: 600;
}}

QPushButton#PrimaryBlue:hover {{
    background-color: #0E63DB;
}}

QPushButton#SecondaryBtn {{
    background-color: #EEF0F5;
    color: {TEXT_PRIMARY};
    border: none;
    border-radius: 10px;
    padding: 8px 14px;
    font-weight: 600;
}}

QPushButton#SecondaryBtn:hover {{
    background-color: #E2E6EF;
}}

QPushButton#PlusBtn {{
    background-color: {HAVELLS_RED};
    color: #FFFFFF;
    border: none;
    border-radius: 18px;
    font-size: 20px;
    font-weight: 700;
}}

QPushButton#PlusBtn:hover {{
    background-color: {HAVELLS_RED_HOVER};
}}

QLineEdit, QComboBox, QSpinBox, QTimeEdit {{
    background-color: #FFFFFF;
    border: 1px solid #D8DCE6;
    border-radius: 10px;
    padding: 8px 12px;
    color: {TEXT_PRIMARY};
    selection-background-color: {ACTIVE_BLUE};
}}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QTimeEdit:focus {{
    border: 1.5px solid {ACTIVE_BLUE};
}}

QScrollArea {{
    border: none;
    background: transparent;
}}

QTabWidget::pane {{
    border: none;
    background: transparent;
}}

QTabBar::tab {{
    background: transparent;
    color: {TEXT_SECONDARY};
    padding: 8px 16px;
    font-weight: 600;
    border-bottom: 2px solid transparent;
}}

QTabBar::tab:selected {{
    color: {TEXT_PRIMARY};
    border-bottom: 2px solid {HAVELLS_RED};
}}
"""
