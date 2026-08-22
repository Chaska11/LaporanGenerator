"""Template import dialog: pick a .docx, detect its activity table layout,
and let the user review/assign each detected column to an activity category
before it is saved and activated as a template."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from services.template_registry import (
    CATEGORY_CATALOG,
    TemplateImportError,
    TemplateRegistry,
    build_imported_definition,
    detect_template,
)

IGNORE_LABEL = "(Jangan diimpor)"


class _ButtonBoxCompat:
    """Compatibility shim for tests expecting QDialogButtonBox interface."""

    def __init__(self, ok_button: QPushButton) -> None:
        self._ok = ok_button

    def button(self, role):
        if role == QDialogButtonBox.Ok:
            return self._ok
        return None


class TemplateImportDialog(QDialog):
    def __init__(self, template_registry: TemplateRegistry, parent=None) -> None:
        super().__init__(parent)

        self.template_registry = template_registry
        self._detection = None
        self._docx_path: Path | None = None

        self.setWindowTitle("Impor Template Laporan")
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 12)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Pilih file template laporan (.docx) yang akan diimpor."))

        self.file_edit = QLineEdit()
        self.file_edit.setReadOnly(True)
        self.browse_button = QPushButton("Cari File…")
        self.browse_button.clicked.connect(self._browse)

        file_row = QFormLayout()
        file_row.addRow(self.file_edit, self.browse_button)
        layout.addLayout(file_row)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Nama template (mis. Laporan Farmasi RS X)")
        layout.addWidget(QLabel("Nama Template"))
        layout.addWidget(self.name_edit)

        columns_group = QGroupBox("Kolom Tabel Kegiatan")
        columns_layout = QVBoxLayout(columns_group)

        self.columns_table = QTableWidget(0, 4)
        self.columns_table.setHorizontalHeaderLabels(
            ["Kolom", "Header Deteksi", "Label Tampilan", "Kategori Kegiatan"]
        )
        self.columns_table.setWordWrap(True)
        header = self.columns_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.columns_table.setColumnWidth(0, 60)
        self.columns_table.verticalHeader().setVisible(False)
        columns_layout.addWidget(self.columns_table)

        self.detection_hint = QLabel("")
        self.detection_hint.setProperty("role", "hint")
        self.detection_hint.setWordWrap(True)
        columns_layout.addWidget(self.detection_hint)

        layout.addWidget(columns_group)

        self.ok_button = QPushButton("OK")
        self.ok_button.setObjectName("primary")
        self.ok_button.setMinimumWidth(100)
        self.ok_button.clicked.connect(self._on_accept)
        self.ok_button.setEnabled(False)

        self.cancel_button = QPushButton("Batal")
        self.cancel_button.setMinimumWidth(100)
        self.cancel_button.clicked.connect(self.reject)

        button_row = QHBoxLayout()
        button_row.addStretch()
        button_row.addWidget(self.cancel_button)
        button_row.addWidget(self.ok_button)
        layout.addLayout(button_row)

        # Backward compatibility for tests expecting QDialogButtonBox
        self.buttons = _ButtonBoxCompat(self.ok_button)

    def _browse(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(self, "Pilih Template", "", "Word Document (*.docx)")
        if not chosen:
            return

        path = Path(chosen)
        try:
            self._detection = detect_template(path)
        except TemplateImportError as error:
            QMessageBox.warning(self, "Impor Gagal", str(error))
            return

        self._docx_path = path
        self.file_edit.setText(str(path))
        self.file_edit.setCursorPosition(len(str(path)))
        self.name_edit.setText(path.stem)
        self._populate_columns()
        self.ok_button.setEnabled(True)

    def _populate_columns(self) -> None:
        assert self._detection is not None

        self.columns_table.setRowCount(0)
        self.columns_table.setRowCount(len(self._detection.columns))

        for row_index, column in enumerate(self._detection.columns):
            self.columns_table.setItem(row_index, 0, QTableWidgetItem(str(column.column_index + 1)))

            header_item = QTableWidgetItem(column.header)
            header_item.setToolTip(column.header)
            header_item.setFlags(header_item.flags() & ~Qt.ItemIsEditable)
            self.columns_table.setItem(row_index, 1, header_item)

            label_item = QTableWidgetItem()
            label_item.setToolTip("Ubah label jika ingin tampil beda dari nama kategori bawaan")
            self.columns_table.setItem(row_index, 2, label_item)

            category_combo = QComboBox()
            category_combo.setMinimumWidth(180)
            # Sama seperti _apply_combobox_fix di MainWindow: memaksa QListView
            # agar QSS (teks putih di atas latar gelap saat dropdown terbuka)
            # bekerja sempurna di macOS.
            category_combo.setView(QListView())
            category_combo.addItem(IGNORE_LABEL)
            category_combo.currentIndexChanged.connect(
                lambda _index, row=row_index: self._sync_label_for_row(row)
            )
            for key, info in CATEGORY_CATALOG.items():
                category_combo.addItem(info.label, key)
                if key == column.key:
                    category_combo.setCurrentIndex(category_combo.count() - 1)
            self.columns_table.setCellWidget(row_index, 3, category_combo)
            self._sync_label_for_row(row_index)

        summary = f"{len(self._detection.columns)} kolom terdeteksi; periksa pemetaan sebelum menyimpan."
        self.detection_hint.setText(summary)

    def _sync_label_for_row(self, row_index: int) -> None:
        """Pre-fill the editable label from the chosen category (or the
        detected header when the column is not mapped yet). The user can then
        overwrite it to correct any mismatch."""
        combo = self.columns_table.cellWidget(row_index, 3)
        if combo is None:
            return
        key = combo.currentData()
        if key:
            value = CATEGORY_CATALOG[key].label
        else:
            header_item = self.columns_table.item(row_index, 1)
            value = header_item.text() if header_item else ""
        item = self.columns_table.item(row_index, 2)
        if item is not None and not item.text():
            item.setText(value)

    def _on_accept(self) -> None:
        if self._docx_path is None or self._detection is None:
            return

        selected_keys: list[tuple[int, str | None, str | None]] = []
        for row_index, column in enumerate(self._detection.columns):
            combo = self.columns_table.cellWidget(row_index, 3)
            if combo is None:
                continue
            key = combo.currentData()
            label_item = self.columns_table.item(row_index, 2)
            label = label_item.text().strip() if label_item is not None else ""
            selected_keys.append((column.column_index, key, label or None))

        if not any(key for _, key, _ in selected_keys):
            QMessageBox.warning(
                self,
                "Tidak Ada Kolom Dipilih",
                "Pilih setidaknya satu kolom untuk diimpor sebagai kategori kegiatan.",
            )
            return

        definition = build_imported_definition(
            self._docx_path,
            self.name_edit.text(),
            self._detection,
            selected_keys,
        )
        self.template_registry.save_imported(definition)
        self.template_registry.set_active(definition.id)

        self.accept()
