from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListView,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
import logging

from services.activity_planner import ActivityPlanner
from services.activity_draft_repository import ActivityDraftRepository
from services.app_settings_repository import AppSettingsRepository
from services.document_generator import DocumentGenerator
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from services.template_registry import BUILTIN_TEMPLATE, TemplateRegistry
from services.template_thumbnail import ensure_thumbnail, remove_thumbnail
from ui.pages.activity_page import ActivityPage
from ui.pages.dashboard_page import DashboardPage
from ui.pages.input_page import InputPage
from ui.pages.preview_page import PreviewPage
from ui.pages.settings_page import SettingsPage
from ui.template_import_dialog import TemplateImportDialog
from utils.constants import APP_VERSION
from utils.report_state import ReportState

log = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    # Ordered to match the actual workflow: configure master data first
    # (Settings), then per-report details (Input), then fill daily counts
    # (Activity), then review/generate (Preview).
    PAGE_NAMES = (
        "Dashboard",
        "Pengaturan",
        "Data Laporan",
        "Aktivitas",
        "Pratinjau",
    )
    DASHBOARD_PAGE_INDEX = 0
    SETTINGS_PAGE_INDEX = 1
    INPUT_PAGE_INDEX = 2
    ACTIVITY_PAGE_INDEX = 3
    PREVIEW_PAGE_INDEX = 4

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle(f"Laporan Generator v{APP_VERSION}")
        self.setMinimumSize(960, 600)

        self.report_state = ReportState()

        self.employee_repository = EmployeeRepository()
        self.signer_repository = SignerRepository()
        self.holiday_repository = HolidayRepository()
        self.leave_repository = LeaveRepository()
        self.app_settings_repository = AppSettingsRepository()
        self.document_generator = DocumentGenerator(self.app_settings_repository)
        self.activity_planner = ActivityPlanner()
        self.activity_draft_repository = ActivityDraftRepository()
        self.template_registry = TemplateRegistry(self.app_settings_repository)
        self.report_state.template = self.template_registry.get_active()

        self._create_pages()
        self._create_ui()
        self._create_status_bar()
        self._connect_signals()

        # Memaksa seluruh QComboBox di semua halaman menggunakan QListView
        # agar stylesheet QSS (warna oranye & teks putih) bekerja sempurna di macOS
        self._apply_combobox_fix()
        self._install_shortcuts()

        self._show_page(0)

    def _apply_combobox_fix(self) -> None:
        for combo in self.findChildren(QComboBox):
            combo.setView(QListView())

    def _install_shortcuts(self) -> None:
        """Add keyboard shortcuts: Ctrl+1..5 jump between pages, Ctrl+S saves
        the Settings page. Shortcuts are kept as attributes so Qt does not
        garbage-collect them."""
        self._shortcuts: list[QShortcut] = []

        for index in range(len(self.PAGE_NAMES)):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self)
            shortcut.activated.connect(lambda page=index: self._show_page(page))
            self._shortcuts.append(shortcut)

        save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        save_shortcut.activated.connect(self._save_from_shortcut)
        self._shortcuts.append(save_shortcut)

    def _save_from_shortcut(self) -> None:
        if self.stacked_widget.currentIndex() != self.SETTINGS_PAGE_INDEX:
            self.statusBar().showMessage(
                "Simpan (Ctrl+S) hanya berlaku di halaman Pengaturan.", 5000
            )
            return
        self.settings_page._on_save_settings()

    def _create_pages(self) -> None:
        self.dashboard_page = DashboardPage(
            self.employee_repository,
            self.signer_repository,
            self.holiday_repository,
            self.leave_repository,
            self.app_settings_repository,
        )
        self.settings_page = SettingsPage(
            self.employee_repository,
            self.signer_repository,
            self.app_settings_repository,
        )
        self.input_page = InputPage(
            self.employee_repository,
            self.signer_repository,
            self.holiday_repository,
            self.leave_repository,
            self.app_settings_repository,
            self.report_state,
            self.document_generator,
            self.activity_planner,
        )
        self.activity_page = ActivityPage(self.activity_draft_repository)
        self.preview_page = PreviewPage(self.report_state, self.document_generator, self.app_settings_repository)

    def _create_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = self._create_sidebar()
        main_layout.addWidget(sidebar)

        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setObjectName("root")
        for page in (
            self.dashboard_page,
            self.settings_page,
            self.input_page,
            self.activity_page,
            self.preview_page,
        ):
            self.stacked_widget.addWidget(page)

        main_layout.addWidget(self.stacked_widget, 1)

    def _create_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 12)
        sidebar_layout.setSpacing(2)

        brand = QLabel("Laporan Generator")
        brand.setObjectName("sidebarBrand")
        sidebar_layout.addWidget(brand)

        brand_sub = QLabel(f"Farmasi version {APP_VERSION}")
        brand_sub.setObjectName("sidebarSub")
        sidebar_layout.addWidget(brand_sub)

        self.dashboard_button = QPushButton(self.PAGE_NAMES[0])
        self.settings_button = QPushButton(self.PAGE_NAMES[1])
        self.input_button = QPushButton(self.PAGE_NAMES[2])
        self.activity_button = QPushButton(self.PAGE_NAMES[3])
        self.preview_button = QPushButton(self.PAGE_NAMES[4])

        self.sidebar_buttons = (
            self.dashboard_button,
            self.settings_button,
            self.input_button,
            self.activity_button,
            self.preview_button,
        )
        for button in self.sidebar_buttons:
            button.setCheckable(True)

        for index, button in enumerate(self.sidebar_buttons):
            button.setToolTip(f"{self.PAGE_NAMES[index]} (Ctrl+{index + 1})")

        sidebar_layout.addWidget(self.dashboard_button)
        sidebar_layout.addWidget(self.settings_button)
        sidebar_layout.addWidget(self.input_button)
        sidebar_layout.addWidget(self.activity_button)
        sidebar_layout.addWidget(self.preview_button)
        sidebar_layout.addStretch()

        return sidebar

    def _create_status_bar(self) -> None:
        self.statusBar().showMessage("Siap")

    def _connect_signals(self) -> None:
        self.dashboard_button.clicked.connect(lambda: self._show_page(0))
        self.settings_button.clicked.connect(lambda: self._show_page(1))
        self.input_button.clicked.connect(lambda: self._show_page(2))
        self.activity_button.clicked.connect(lambda: self._show_page(3))
        self.preview_button.clicked.connect(lambda: self._show_page(4))

        self.input_page.activity_generated.connect(self._on_activity_generated)
        self.settings_page.settings_saved.connect(self.input_page.refresh_master_data)
        self.settings_page.settings_saved.connect(self.input_page.sync_activity_page)
        self.settings_page.settings_saved.connect(
            lambda: self.statusBar().showMessage("Pengaturan berhasil disimpan.", 5000)
        )
        self.input_page.show_preview_requested.connect(lambda: self._show_page(self.PREVIEW_PAGE_INDEX))
        self.input_page.message_requested.connect(
            lambda message: self.statusBar().showMessage(message, 6000)
        )
        # "Buat Kalender" fills the Activity grid, so take the user there.
        self.input_page.generate_activity_button.clicked.connect(
            lambda: self._show_page(self.ACTIVITY_PAGE_INDEX)
        )

        self.dashboard_page.go_settings_button.clicked.connect(lambda: self._show_page(self.SETTINGS_PAGE_INDEX))
        self.dashboard_page.go_input_button.clicked.connect(lambda: self._show_page(self.INPUT_PAGE_INDEX))
        self.dashboard_page.template_changed.connect(self._on_template_changed)
        self.dashboard_page.import_template_requested.connect(self._import_template)
        self.dashboard_page.delete_template_requested.connect(self._delete_template)
        self.settings_page.delete_template_requested.connect(self._delete_template)
        self.settings_page.templates_changed.connect(self._on_templates_changed)
        self.settings_page.template_activated.connect(self._on_template_selected)
        self.settings_page.import_template_requested.connect(self._import_template)
        self.input_page.template_changed.connect(self._on_template_selected)

    def _on_activity_generated(self, records: list, template) -> None:
        self.activity_page.load_records(records, template)

    def _on_template_changed(self, template_id: str) -> None:
        self.template_registry.set_active(template_id)
        template = self.template_registry.get_active()
        self.report_state.template = template
        self.settings_page.refresh_templates(template_id)
        self.input_page.sync_template_selection()
        self.input_page.sync_activity_page()

    def _on_templates_changed(self) -> None:
        self.dashboard_page.refresh_summary()
        self.input_page.sync_template_selection()
        self.input_page.sync_activity_page()

    def _on_template_selected(self, template_id: str) -> None:
        """Apply a template chosen in Settings or on the Input page and keep
        every other page in sync with the new active template."""
        template = self.template_registry.get(template_id)
        if template is None:
            return

        self.template_registry.set_active(template.id)
        self.report_state.template = template
        self.settings_page.refresh_templates(template.id)
        if self.input_page.template_combo.currentData() != template.id:
            self.input_page.sync_template_selection()
        self.input_page.sync_activity_page()
        self.dashboard_page.refresh_summary()
        self.preview_page.refresh_preview()
        self.statusBar().showMessage(f"Template aktif: {template.name}", 5000)

    def _import_template(self) -> None:
        dialog = TemplateImportDialog(self.template_registry, self)
        # Memaksa QComboBox di dalam dialog popup Impor Template ikut diperbaiki
        for combo in dialog.findChildren(QComboBox):
            combo.setView(QListView())

        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        template = self.template_registry.get_active()
        self._generate_imported_thumbnail(template)
        self.report_state.template = template
        self.dashboard_page.refresh_summary()
        self.settings_page.refresh_templates(template.id)
        self.input_page.sync_template_selection()

    def _generate_imported_thumbnail(self, template) -> None:
        if not template.id.startswith("imported_"):
            return

        progress = QProgressDialog(
            f'Membuat pratinjau "{template.name}"…',
            None,
            0,
            0,
            self,
        )
        progress.setWindowTitle("Membuat Pratinjau Template")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setCancelButton(None)
        progress.show()
        QApplication.processEvents()
        try:
            ensure_thumbnail(template, self.app_settings_repository)
        finally:
            progress.close()

    def _delete_template(self, template_id: str) -> None:
        template = self.template_registry.get(template_id)
        if template is None or template.id == BUILTIN_TEMPLATE.id or not template.id.startswith("imported_"):
            return

        confirmed = QMessageBox.question(
            self,
            "Hapus Template",
            f"Hapus template \"{template.name}\"?\n"
            "Salinan .docx internal juga akan dihapus dari disk.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if confirmed != QMessageBox.Yes:
            return

        remove_thumbnail(template)
        try:
            if template.template_path.exists():
                template.template_path.unlink()
        except OSError as error:
            # The registry entry is still removed; a stale file on disk is
            # not worth blocking the delete over.
            log.debug("Tidak dapat menghapus file template %s: %s", template.template_path, error)

        self.template_registry.delete_imported(template_id)
        if self.report_state.template.id == template_id:
            self.template_registry.set_active(BUILTIN_TEMPLATE.id)

        self.report_state.template = self.template_registry.get_active()
        self.dashboard_page.refresh_summary()
        self.settings_page.refresh_templates()
        self.input_page.sync_template_selection()
        self.input_page.sync_activity_page()
        self.preview_page.refresh_preview()

    def _show_page(self, index: int) -> None:
        # Warn before leaving Settings with unsaved changes.
        current_index = self.stacked_widget.currentIndex()
        if current_index == self.SETTINGS_PAGE_INDEX and index != current_index:
            if not self.settings_page.confirm_unsaved(self):
                return

        self.stacked_widget.setCurrentIndex(index)
        self.statusBar().showMessage(self.PAGE_NAMES[index])

        for button_index, button in enumerate(self.sidebar_buttons):
            button.setChecked(button_index == index)

        if index == self.DASHBOARD_PAGE_INDEX:
            self.dashboard_page.refresh_summary()
        elif index == self.INPUT_PAGE_INDEX:
            self.input_page.refresh_master_data()
        elif index in (self.ACTIVITY_PAGE_INDEX, self.PREVIEW_PAGE_INDEX):
            self.input_page.sync_activity_page()

        if index == self.PREVIEW_PAGE_INDEX:
            self.preview_page.refresh_preview()

    def closeEvent(self, event) -> None:
        # Same unsaved-changes guard as page navigation, applied to closing
        # the whole window.
        if self.settings_page.is_dirty() and not self.settings_page.confirm_unsaved(self):
            event.ignore()
            return

        # Refuse to close while a generation QThread is running (LibreOffice
        # can take up to 60s); destroying it mid-work would kill the write.
        if self.preview_page.is_generating():
            event.ignore()
            QMessageBox.information(
                self,
                "Sedang Memproses",
                "Dokumen sedang dibuat. Coba tutup aplikasi lagi setelah proses selesai.",
            )
            return

        event.accept()
        super().closeEvent(event)
