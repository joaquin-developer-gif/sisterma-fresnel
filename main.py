"""Punto de entrada de Wireless Link Planner AI."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from controllers.main_controller import MainController
from views.main_window import MainWindow


def main() -> int:
    """Inicializa la aplicación Qt."""
    app = QApplication(sys.argv)

    qss_path = Path(__file__).parent / "assets" / "styles.qss"
    if qss_path.exists():
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))

    window = MainWindow()
    controller = MainController(window)
    window.set_controller(controller)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
