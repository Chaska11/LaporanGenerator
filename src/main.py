import logging
import logging.handlers
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from database.db import init_db
from ui.main_window import MainWindow
from ui.style import MAIN_STYLESHEET
from utils.app_paths import LOG_DIR
from utils.resources import resource_path

LOG_FILENAME = "laporan_generator.log"


def setup_logging() -> None:
    """Log to file (rotating) and console so problems on end-user machines
    can be diagnosed from ~/.laporan_generator/logs."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_DIR / LOG_FILENAME,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[file_handler, logging.StreamHandler()],
    )


def report_crash(exc_type, exc_value, exc_tb) -> None:
    """Persist any unhandled exception to the log and tell the user."""
    if exc_type is KeyboardInterrupt:
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return

    logging.getLogger("crash").critical(
        "Unhandled exception", exc_info=(exc_type, exc_value, exc_tb)
    )
    if QApplication.instance() is not None:
        try:
            QMessageBox.critical(
                None,
                "Terjadi Kesalahan",
                "Aplikasi menemukan kesalahan tak terduga.\n\n"
                f"{exc_type.__name__}: {exc_value}\n\n"
                f"Detail teknis tersimpan di:\n{LOG_DIR / LOG_FILENAME}",
            )
        except Exception:  # noqa: BLE001 - never let the dialog itself crash
            pass


class Application(QApplication):
    """QApplication that reports (instead of only printing) exceptions that
    escape Qt slots/event handlers — PySide6 swallows those silently."""

    def notify(self, receiver, event) -> bool:
        try:
            return super().notify(receiver, event)
        except Exception:
            report_crash(*sys.exc_info())
            return False


def main() -> None:
    setup_logging()
    sys.excepthook = report_crash
    init_db()

    app = Application(sys.argv)
    app.setStyleSheet(MAIN_STYLESHEET)

    icon_path = resource_path("src/resources/app.ico")
    app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.resize(1024, 768)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
