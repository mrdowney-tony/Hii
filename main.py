"""Entry point for Havells DigiTap Desktop."""

from __future__ import annotations

import sys
from PyQt6.QtWidgets import QApplication

from digitap.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Havells DigiTap Desktop")
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
