"""Template import dialog: pick a .docx, detect its activity table layout,
and let the user review/assign each detected column to an activity category
before it is saved and activated as a template."""

from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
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
        self.browse_button = QDialogButtonBox(QDialogButtonBox.Open)
        self.browse_button.openClicked.connect(self._browse)

        file_row = QFormLayout()
        file_row.addRow(self.file_edit, self.browse_button)
        layout.addLayout(file_row)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Nama template (mis. Laporan Farmasi RS X)")
        layout.addWidget(QLabel("Nama Template"))
        layout.addWidget(self.name_edit)

        columns_group = QGroupBox("Kolom Tabel Kegiatan")
        columns_layout = QVBoxLayout(columns_group)

        self.columns_table = QTableWidget(0, 3)
        self.columns_table.setHorizontalHeaderLabels(["Kolom", "Header Deteksi", "Kategori Kegiatan"])
        self.columns_table.horizontalHeader().setStretchLastSection(True)
        self.columns_table.setColumnWidth(0, 60)
        self.columns_table.setColumnWidth(1, 280)
        self.columns_table.verticalHeader().setVisible(False)
        columns_layout.addWidget(self.columns_table)

        self.detection_hint = QLabel("")
        self.detection_hint.setProperty("role", "hint")
        self.detection_hint.setWordWrap(True)
        columns_layout.addWidget(self.detection_hint)

        layout.addWidget(columns_group)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self._on_accept)
        self.buttons.rejected.connect(self.reject)
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(False)
        layout.addWidget(self.buttons)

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
        self.name_edit.setText(path.stem)
        self._populate_columns()
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(True)

    def _populate_columns(self) -> None:
        assert self._detection is not None

        self.columns_table.setRowCount(0)
        self.columns_table.setRowCount(len(self._detection.columns))

        for row_index, column in enumerate(self._detection.columns):
            self.columns_table.setItem(row_index, 0, QTableWidgetItem(str(column.column_index + 1)))

            header_item = QTableWidgetItem(column.header)
            header_item.setToolTip(column.header)
            self.columns_table.setItem(row_index, 1, header_item)

            category_combo = QComboBox()
            category_combo.addItem(IGNORE_LABEL)
            for key, info in CATEGORY_CATALOG.items():
                category_combo.addItem(info.label, key)
                if key == column.key:
                    category_combo.setCurrentIndex(category_combo.count() - 1)
            self.columns_table.setCellWidget(row_index, 2, category_combo)

        summary = f"{len(self._detection.columns)} kolom terdeteksi; periksa pemetaan sebelum menyimpan."
        self.detection_hint.setText(summary)

    def _on_accept(self) -> None:
        if self._docx_path is None or self._detection is None:
            return

        selected_keys: list[tuple[int, str | None]] = []
        for row_index, column in enumerate(self._detection.columns):
            combo = self.columns_table.cellWidget(row_index, 2)
            if combo is None:
                continue
            key = combo.currentData()
            selected_keys.append((column.column_index, key))

        if not any(key for _, key in selected_keys):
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
