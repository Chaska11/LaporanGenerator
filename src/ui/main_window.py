from PySide6.QtWidgets import QMainWindow, QStackedWidget

from ui.pages.dashboard_page import DashboardPage
from ui.pages.input_page import InputPage
from ui.pages.preview_page import PreviewPage
from ui.pages.settings_page import SettingsPage


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("Laporan Generator")

        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        self.dashboard_page = DashboardPage()
        self.input_page = InputPage()
        self.preview_page = PreviewPage()
        self.settings_page = SettingsPage()

        self.stacked_widget.addWidget(self.dashboard_page)
        self.stacked_widget.addWidget(self.input_page)
        self.stacked_widget.addWidget(self.preview_page)
        self.stacked_widget.addWidget(self.settings_page)

        self.stacked_widget.setCurrentWidget(self.dashboard_page)
