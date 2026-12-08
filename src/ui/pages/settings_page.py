from pathlib import Path
import shutil
import sys

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.employee import Employee
from models.signer import Signer
from database.db import transaction
from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.signer_repository import SignerRepository
from services.template_registry import BUILTIN_TEMPLATES, TemplateImportError, TemplateRegistry
from services.template_thumbnail import copy_thumbnail
from ui.widgets.auto_height_table import AutoHeightTable
from ui.widgets.page_header import PageHeader

EMPLOYEE_COLUMNS = ("Nama", "NIP", "Pangkat", "Golongan", "Jabatan")
SIGNER_COLUMNS = ("Nama", "Jabatan", "Pangkat", "NIP")

TEMPLATE_COLUMNS = ("Nama", "Jenis", "Status")


class SettingsPage(QWidget):
    settings_saved = Signal()
    templates_changed = Signal()
    delete_template_requested = Signal(str)
    import_template_requested = Signal()
    template_activated = Signal(str)

    def __init__(
        self,
        employee_repository: EmployeeRepository,
        signer_repository: SignerRepository,
        app_settings_repository: AppSettingsRepository,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.employee_repository = employee_repository
        self.signer_repository = signer_repository
        self.app_settings_repository = app_settings_repository
        self.template_registry = TemplateRegistry(app_settings_repository)
        self._dirty = False

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        outer_layout.addWidget(scroll_area, 1)

        content = QWidget()
        layout = QVBoxLayout(content)

        layout.addWidget(
            PageHeader("Pengaturan", "Kelola data master: pegawai, penandatangan, template, dan folder output.")
        )

        layout.addWidget(self._create_employee_master_group())
        layout.addWidget(self._create_signer_master_group())
        layout.addWidget(self._create_template_management_group())
        layout.addWidget(self._create_default_output_group())

        layout.addStretch()

        scroll_area.setWidget(content)

        # Keep Save reachable at all times, mirroring the Input page footer.
        action_bar = QFrame()
        action_bar.setObjectName("inputActionBar")
        action_layout = QHBoxLayout(action_bar)
        action_layout.setContentsMargins(16, 10, 16, 10)
        action_layout.addLayout(self._create_buttons())
        outer_layout.addWidget(action_bar)

        self._saved_timer = QTimer(self)
        self._saved_timer.setSingleShot(True)
        self._saved_timer.timeout.connect(lambda: self.saved_label.setVisible(False))

        self._connect_signals()
        self._load_data()
        self._update_unsaved_label()

    def _create_employee_master_group(self) -> QGroupBox:
        group_box = QGroupBox("Master Pegawai")

        layout = QVBoxLayout(group_box)

        self.employee_name_edit = QLineEdit()
        self.employee_name_edit.setPlaceholderText("Nama")
        self.employee_nip_edit = QLineEdit()
        self.employee_nip_edit.setPlaceholderText("NIP")
        self.employee_rank_edit = QLineEdit()
        self.employee_rank_edit.setPlaceholderText("Pangkat")
        self.employee_group_edit = QLineEdit()
        self.employee_group_edit.setPlaceholderText("Golongan")
        self.employee_position_edit = QLineEdit()
        self.employee_position_edit.setPlaceholderText("Jabatan")

        self.add_employee_button = QPushButton("Tambah")
        self.remove_employee_button = QPushButton("Hapus Terpilih")

        input_row = QHBoxLayout()
        for field in (
            self.employee_name_edit,
            self.employee_nip_edit,
            self.employee_rank_edit,
            self.employee_group_edit,
            self.employee_position_edit,
        ):
            input_row.addWidget(field)
        input_row.addWidget(self.add_employee_button)
        layout.addLayout(input_row)

        self.employee_table = AutoHeightTable()
        self.employee_table.setColumnCount(len(EMPLOYEE_COLUMNS))
        self.employee_table.setHorizontalHeaderLabels(EMPLOYEE_COLUMNS)
        self._style_table(self.employee_table, stretch_all=True)
        self._enable_master_editing(self.employee_table)
        layout.addWidget(self.employee_table)

        remove_employee_row = QHBoxLayout()
        remove_employee_row.addStretch()
        remove_employee_row.addWidget(self.remove_employee_button)
        layout.addLayout(remove_employee_row)

        return group_box

    def _create_signer_master_group(self) -> QGroupBox:
        group_box = QGroupBox("Master Penandatangan")

        layout = QVBoxLayout(group_box)

        self.signer_name_edit = QLineEdit()
        self.signer_name_edit.setPlaceholderText("Nama")
        self.signer_position_edit = QLineEdit()
        self.signer_position_edit.setPlaceholderText("Jabatan")
        self.signer_rank_edit = QLineEdit()
        self.signer_rank_edit.setPlaceholderText("Pangkat")
        self.signer_nip_edit = QLineEdit()
        self.signer_nip_edit.setPlaceholderText("NIP")

        self.add_signer_button = QPushButton("Tambah")
        self.remove_signer_button = QPushButton("Hapus Terpilih")

        input_row = QHBoxLayout()
        for field in (
            self.signer_name_edit,
            self.signer_position_edit,
            self.signer_rank_edit,
            self.signer_nip_edit,
        ):
            input_row.addWidget(field)
        input_row.addWidget(self.add_signer_button)
        layout.addLayout(input_row)

        self.signer_table = AutoHeightTable()
        self.signer_table.setColumnCount(len(SIGNER_COLUMNS))
        self.signer_table.setHorizontalHeaderLabels(SIGNER_COLUMNS)
        self._style_table(self.signer_table, stretch_all=True)
        self._enable_master_editing(self.signer_table)
        layout.addWidget(self.signer_table)

        remove_signer_row = QHBoxLayout()
        remove_signer_row.addStretch()
        remove_signer_row.addWidget(self.remove_signer_button)
        layout.addLayout(remove_signer_row)

        return group_box

    def _add_master_row(self, table: QTableWidget, values: tuple[str, ...]) -> None:
        row = table.rowCount()
        table.insertRow(row)

        for column, value in enumerate(values):
            # Keep the item editable so a mistyped value can be corrected
            # in place (double-click the cell).
            item = QTableWidgetItem(value)
            item.setToolTip(value)
            table.setItem(row, column, item)

    def _create_template_management_group(self) -> QGroupBox:
        group_box = QGroupBox("Pengelolaan Template")

        layout = QVBoxLayout(group_box)

        self.template_table = AutoHeightTable()
        self.template_table.setColumnCount(len(TEMPLATE_COLUMNS))
        self.template_table.setHorizontalHeaderLabels(TEMPLATE_COLUMNS)
        self._style_table(self.template_table)
        self.template_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.template_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.template_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        layout.addWidget(self.template_table)

        self.activate_template_button = QPushButton("Jadikan Aktif")
        self.activate_template_button.setObjectName("primary")
        self.activate_template_button.setToolTip(
            "Pakai template ini untuk laporan yang sedang dibuat"
        )
        self.import_template_button = QPushButton("Impor Template…")
        self.import_template_button.setToolTip("Mengimpor file .docx sebagai template baru")
        self.copy_template_button = QPushButton("Duplikat")
        self.copy_template_button.setToolTip("Membuat salinan template yang bisa diubah/dihapus secara terpisah")
        self.extract_template_button = QPushButton("Simpan .docx…")
        self.extract_template_button.setToolTip(
            "Menyimpan file sumber template ke folder pilihan, misalnya untuk diedit di Word lalu diimpor kembali"
        )
        self.delete_template_button = QPushButton("Hapus")
        self.delete_template_button.setToolTip("Menghapus template impor beserta file .docx sumbernya")

        primary_row = QHBoxLayout()
        primary_row.addWidget(self.activate_template_button)
        primary_row.addWidget(self.import_template_button)
        primary_row.addStretch()
        layout.addLayout(primary_row)

        secondary_row = QHBoxLayout()
        secondary_row.addWidget(self.copy_template_button)
        secondary_row.addWidget(self.extract_template_button)
        secondary_row.addWidget(self.delete_template_button)
        secondary_row.addStretch()
        layout.addLayout(secondary_row)

        hint = QLabel(
            "Pilih satu baris lalu klik \"Jadikan Aktif\" agar template itu dipakai "
            "saat membuat laporan. Klik dua kali nama template untuk mengaktifkannya juga."
        )
        hint.setWordWrap(True)
        hint.setProperty("role", "hint")
        layout.addWidget(hint)

        return group_box

    def _style_table(self, table: QTableWidget, stretch_all: bool = False) -> None:
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(34)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        if stretch_all:
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

    def _enable_master_editing(self, table: QTableWidget) -> None:
        """Let the user fix a mistyped name/jabatan/NIP directly in the row
        (double-click a cell to edit). Values are read back on save, so no
        separate dialog is needed."""
        table.setEditTriggers(
            QAbstractItemView.DoubleClicked
            | QAbstractItemView.EditKeyPressed
            | QAbstractItemView.AnyKeyPressed
        )

    def _create_default_output_group(self) -> QGroupBox:
        group_box = QGroupBox("Folder & Aplikasi Eksternal")

        form_layout = QFormLayout(group_box)

        self.default_folder_edit = QLineEdit()
        self.default_folder_edit.setReadOnly(True)
        self.default_folder_edit.setPlaceholderText("Belum dipilih")

        self.select_default_folder_button = QPushButton("Pilih Folder")

        folder_widget = QWidget()
        folder_layout = QHBoxLayout(folder_widget)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        folder_layout.addWidget(self.default_folder_edit)
        folder_layout.addWidget(self.select_default_folder_button)

        form_layout.addRow(QLabel("Folder Default"), folder_widget)

        self.libreoffice_edit = QLineEdit()
        self.libreoffice_edit.setPlaceholderText("Otomatis (kosongkan bila LibreOffice terpasang standar)")

        self.select_libreoffice_button = QPushButton("Pilih File")

        libreoffice_widget = QWidget()
        libreoffice_layout = QHBoxLayout(libreoffice_widget)
        libreoffice_layout.setContentsMargins(0, 0, 0, 0)
        libreoffice_layout.addWidget(self.libreoffice_edit)
        libreoffice_layout.addWidget(self.select_libreoffice_button)

        form_layout.addRow(QLabel("Path LibreOffice"), libreoffice_widget)

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.unsaved_label = QLabel("Perubahan belum disimpan")
        self.unsaved_label.setProperty("role", "hint")
        self.unsaved_label.setVisible(False)

        self.saved_label = QLabel("✓ Pengaturan tersimpan")
        self.saved_label.setProperty("role", "success")
        self.saved_label.setVisible(False)

        self.save_settings_button = QPushButton("Simpan Pengaturan")
        self.save_settings_button.setObjectName("primary")
        self.save_settings_button.setToolTip("Simpan semua perubahan (Ctrl+S)")

        buttons_layout.addWidget(self.unsaved_label)
        buttons_layout.addWidget(self.saved_label)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.save_settings_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.select_default_folder_button.clicked.connect(self._select_default_output_folder)
        self.select_libreoffice_button.clicked.connect(self._select_libreoffice_path)
        self.libreoffice_edit.textChanged.connect(lambda _text: self._mark_dirty())
        self.add_employee_button.clicked.connect(self._add_employee)
        self.remove_employee_button.clicked.connect(lambda: self._remove_selected_row(self.employee_table))
        self.add_signer_button.clicked.connect(self._add_signer)
        self.remove_signer_button.clicked.connect(lambda: self._remove_selected_row(self.signer_table))
        self.employee_table.itemChanged.connect(self._on_master_item_changed)
        self.signer_table.itemChanged.connect(self._on_master_item_changed)
        self.save_settings_button.clicked.connect(self._on_save_settings)
        self.activate_template_button.clicked.connect(self._activate_selected_template)
        self.import_template_button.clicked.connect(self.import_template_requested.emit)
        self.copy_template_button.clicked.connect(self._copy_template)
        self.extract_template_button.clicked.connect(self._extract_template)
        self.delete_template_button.clicked.connect(self._request_delete_template)
        self.template_table.currentCellChanged.connect(lambda *_: self._update_template_button_state())
        self.template_table.cellDoubleClicked.connect(lambda *_: self._activate_selected_template())

    def _load_data(self) -> None:
        self._loading_master_data = True
        for employee in self.employee_repository.get_all():
            self._add_master_row(
                self.employee_table,
                (employee.name, employee.nip, employee.rank, employee.group, employee.position),
            )

        for signer in self.signer_repository.get_all():
            self._add_master_row(
                self.signer_table,
                (signer.name, signer.position, signer.rank, signer.nip),
            )

        default_folder = self.app_settings_repository.get_default_output_folder()
        if default_folder:
            self.default_folder_edit.setText(default_folder)
            self.default_folder_edit.setCursorPosition(0)

        libreoffice_path = self.app_settings_repository.get_libreoffice_path()
        if libreoffice_path:
            self.libreoffice_edit.setText(libreoffice_path)
            self.libreoffice_edit.setCursorPosition(0)
        self._loading_master_data = False

        self.refresh_templates()

    def refresh_templates(self, select_template_id: str = "") -> None:
        """Reload the template table from the registry (also used to sync
        after a template is copied/deleted from another page)."""
        active_id = self.template_registry.get_active().id
        selected_id = select_template_id or self._selected_template_id()
        self.template_table.setRowCount(0)
        row_to_select = -1

        for template in self.template_registry.all():
            row = self.template_table.rowCount()
            self.template_table.insertRow(row)

            name_item = QTableWidgetItem(template.name)
            name_item.setData(Qt.UserRole, template.id)
            name_item.setToolTip(template.name)

            is_builtin = template.id in {builtin.id for builtin in BUILTIN_TEMPLATES}
            kind_item = QTableWidgetItem("Bawaan" if is_builtin else "Impor")
            status_item = QTableWidgetItem("Aktif" if template.id == active_id else "")

            if template.id == active_id:
                font = name_item.font()
                font.setBold(True)
                name_item.setFont(font)

            self.template_table.setItem(row, 0, name_item)
            self.template_table.setItem(row, 1, kind_item)
            self.template_table.setItem(row, 2, status_item)

            if template.id == selected_id or (not selected_id and template.id == active_id):
                row_to_select = row

        if row_to_select >= 0:
            self.template_table.setCurrentCell(row_to_select, 0)

        self._update_template_button_state()

    def _selected_template_id(self) -> str:
        row = self.template_table.currentRow()
        if row < 0:
            return ""
        item = self.template_table.item(row, 0)
        return item.data(Qt.UserRole) if item else ""

    def _update_template_button_state(self) -> None:
        template_id = self._selected_template_id()
        template = self.template_registry.get(template_id) if template_id else None
        active_id = self.template_registry.get_active().id
        is_active = template is not None and template.id == active_id

        self.activate_template_button.setText("Template Aktif" if is_active else "Jadikan Aktif")
        self.activate_template_button.setEnabled(template is not None and not is_active)
        self.copy_template_button.setEnabled(template is not None)
        self.extract_template_button.setEnabled(template is not None)
        self.delete_template_button.setEnabled(
            template is not None and template.id not in {builtin.id for builtin in BUILTIN_TEMPLATES}
        )

    def _activate_selected_template(self) -> None:
        template_id = self._selected_template_id()
        template = self.template_registry.get(template_id) if template_id else None
        if template is None or template.id == self.template_registry.get_active().id:
            return

        self.template_registry.set_active(template.id)
        self.refresh_templates(select_template_id=template.id)
        self.template_activated.emit(template.id)

    def _copy_template(self) -> None:
        template_id = self._selected_template_id()
        template = self.template_registry.get(template_id) if template_id else None
        if template is None:
            return

        try:
            copied = self.template_registry.duplicate(template)
        except TemplateImportError as error:
            QMessageBox.warning(self, "Salin Template Gagal", str(error))
            return

        copy_thumbnail(template, copied)
        self.refresh_templates()
        self.templates_changed.emit()

    def _extract_template(self) -> None:
        template_id = self._selected_template_id()
        template = self.template_registry.get(template_id) if template_id else None
        if template is None:
            return

        target_dir = QFileDialog.getExistingDirectory(self, "Pilih Folder Tujuan")
        if not target_dir:
            return

        source = Path(template.template_path)
        if not source.exists():
            QMessageBox.warning(self, "Gagal Menyimpan Template", "File .docx sumber template tidak ditemukan.")
            return

        try:
            shutil.copy2(source, Path(target_dir) / source.name)
        except OSError as error:
            QMessageBox.warning(self, "Gagal Menyimpan Template", f"Tidak dapat menyalin file.\n\n{error}")
            return

        QMessageBox.information(
            self,
            "Template Tersimpan",
            f"File .docx disalin ke:\n{target_dir}",
        )

    def _request_delete_template(self) -> None:
        template_id = self._selected_template_id()
        if template_id:
            self.delete_template_requested.emit(template_id)

    def _on_master_item_changed(self, item) -> None:
        # itemChanged also fires while the master rows are being (re)populated;
        # ignore those so opening Settings doesn't mark the page dirty.
        if getattr(self, "_loading_master_data", False):
            return
        self._mark_dirty()

    def _on_save_settings(self) -> bool:
        try:
            with transaction() as session:
                self.employee_repository.replace_all(self.get_employees(), session)
                self.signer_repository.replace_all(self.get_signers(), session)
                self.app_settings_repository.set_default_output_folder(self.default_folder_edit.text(), session)
                self.app_settings_repository.set_libreoffice_path(self.libreoffice_edit.text().strip(), session)
        except Exception as error:
            QMessageBox.critical(self, "Gagal Menyimpan", f"Pengaturan tidak dapat disimpan.\n\n{error}")
            return False

        self._dirty = False
        self._update_unsaved_label()
        self.settings_saved.emit()
        self._show_saved_feedback()
        return True

    def _show_saved_feedback(self) -> None:
        """Non-blocking confirmation; a modal popup after every save is
        disruptive when the user is editing several rows."""
        self.saved_label.setVisible(True)
        self._saved_timer.start(2500)

    def _mark_dirty(self) -> None:
        self._dirty = True
        self._update_unsaved_label()

    def _update_unsaved_label(self) -> None:
        self.unsaved_label.setVisible(self._dirty)
        if self._dirty:
            self.saved_label.setVisible(False)

    def is_dirty(self) -> bool:
        return self._dirty

    def confirm_unsaved(self, parent: QWidget) -> bool:
        """Prompt when leaving with unsaved changes. Returns True to proceed."""
        if not self._dirty:
            return True

        answer = QMessageBox.question(
            parent,
            "Perubahan Belum Disimpan",
            "Ada perubahan yang belum disimpan di halaman Settings.\n"
            "Simpan sekarang?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )

        if answer == QMessageBox.Save:
            # Only proceed when the save actually persisted (e.g. a duplicate
            # date violating the unique constraint keeps the window open).
            return self._on_save_settings()
        if answer == QMessageBox.Discard:
            return True
        return False

    def _select_default_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Pilih Folder")

        if folder:
            self.default_folder_edit.setText(folder)
            self.default_folder_edit.setCursorPosition(0)
            self._mark_dirty()

    def _select_libreoffice_path(self) -> None:
        executable_filter = "Program (*.exe);;Semua File (*)" if sys.platform == "win32" else "Semua File (*)"
        chosen, _ = QFileDialog.getOpenFileName(self, "Pilih Aplikasi LibreOffice (soffice)", "", executable_filter)

        if chosen:
            self.libreoffice_edit.setText(chosen)
            self.libreoffice_edit.setCursorPosition(0)
            self._mark_dirty()

    def _add_employee(self) -> None:
        name = self.employee_name_edit.text()

        if not name:
            return

        self._add_master_row(
            self.employee_table,
            (
                name,
                self.employee_nip_edit.text(),
                self.employee_rank_edit.text(),
                self.employee_group_edit.text(),
                self.employee_position_edit.text(),
            ),
        )

        for field in (
            self.employee_name_edit,
            self.employee_nip_edit,
            self.employee_rank_edit,
            self.employee_group_edit,
            self.employee_position_edit,
        ):
            field.clear()

        self._mark_dirty()

    def _add_signer(self) -> None:
        name = self.signer_name_edit.text()

        if not name:
            return

        self._add_master_row(
            self.signer_table,
            (
                name,
                self.signer_position_edit.text(),
                self.signer_rank_edit.text(),
                self.signer_nip_edit.text(),
            ),
        )

        for field in (
            self.signer_name_edit,
            self.signer_position_edit,
            self.signer_rank_edit,
            self.signer_nip_edit,
        ):
            field.clear()

        self._mark_dirty()

    def _remove_selected_row(self, table: QTableWidget) -> None:
        row = table.currentRow()

        if row >= 0:
            table.removeRow(row)
            self._mark_dirty()

    def get_employees(self) -> list[Employee]:
        return [
            Employee(
                name=self.employee_table.item(row, 0).text(),
                nip=self.employee_table.item(row, 1).text(),
                rank=self.employee_table.item(row, 2).text(),
                group=self.employee_table.item(row, 3).text(),
                position=self.employee_table.item(row, 4).text(),
            )
            for row in range(self.employee_table.rowCount())
        ]

    def get_signers(self) -> list[Signer]:
        return [
            Signer(
                name=self.signer_table.item(row, 0).text(),
                position=self.signer_table.item(row, 1).text(),
                rank=self.signer_table.item(row, 2).text(),
                nip=self.signer_table.item(row, 3).text(),
            )
            for row in range(self.signer_table.rowCount())
        ]
