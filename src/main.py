import logging
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from database.db import init_db
from ui.main_window import MainWindow
from ui.style import MAIN_STYLESHEET


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    init_db()

    app = QApplication(sys.argv)
    app.setStyleSheet(MAIN_STYLESHEET)

    icon_path = Path(__file__).resolve().parent / "resources" / "app.ico"
    app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.resize(1024, 768)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
