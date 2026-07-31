import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.style import MAIN_STYLESHEET


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(MAIN_STYLESHEET)

    window = MainWindow()
    window.resize(1024, 768)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
