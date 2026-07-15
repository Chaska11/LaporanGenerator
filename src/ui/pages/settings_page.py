from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SettingsPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)

        title = QLabel("Settings")
        layout.addWidget(title)

        layout.addWidget(self._create_application_group())
        layout.addWidget(self._create_default_output_group())

        layout.addStretch()

        layout.addLayout(self._create_buttons())

    def _create_application_group(self) -> QGroupBox:
        group_box = QGroupBox("Aplikasi")

        form_layout = QFormLayout(group_box)

        app_name_edit = QLineEdit("Laporan Generator")

        version_edit = QLineEdit("1.0.0")
        version_edit.setReadOnly(True)

        form_layout.addRow(QLabel("Nama Aplikasi"), app_name_edit)
        form_layout.addRow(QLabel("Versi"), version_edit)

        return group_box

    def _create_default_output_group(self) -> QGroupBox:
        group_box = QGroupBox("Lokasi Default Output")

        form_layout = QFormLayout(group_box)

        folder_edit = QLineEdit()
        folder_edit.setReadOnly(True)
        folder_edit.setPlaceholderText("Belum dipilih")

        folder_button = QPushButton("Pilih Folder")

        folder_widget = QWidget()
        folder_layout = QHBoxLayout(folder_widget)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        folder_layout.addWidget(folder_edit)
        folder_layout.addWidget(folder_button)

        form_layout.addRow(QLabel("Folder Default"), folder_widget)

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        save_button = QPushButton("Simpan Pengaturan")

        buttons_layout.addStretch()
        buttons_layout.addWidget(save_button)

        return buttons_layout