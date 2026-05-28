"""Entry point for the Control Room for the Future dashboard."""
from __future__ import annotations

import sys


def main() -> None:
    from PyQt6.QtWidgets import QApplication

    from .main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("Control Room for the Future")
    app.setOrganizationName("CRF")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
