from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from services.template_registry import (
    CATEGORY_CATALOG,
    TemplateDefinition,
    TemplateRegistry,
)
from ui.widgets.page_header import PageHeader

WORKFLOW_STEPS = (
    "1. Atur data master (Pegawai, Penandatangan) dan template di halaman Settings.",
    "2. Isi libur/cuti serta data laporan untuk bulan terpilih di halaman Input.",
    "3. Isi jumlah kegiatan harian di halaman Activity.",
    "4. Tinjau lalu buat dokumen DOCX/PDF di halaman Preview.",
)


def _category_label(column) -> str:
    if column.label:
        return column.label
    info = CATEGORY_CATALOG.get(column.key)
    return info.label if info else "Kolom"


class TemplateCard(QFrame):
    """A clickable, modern template card showing name and a numbered
    two-column list of its category columns."""

    selected = Signal(str)

    def __init__(self, template: TemplateDefinition, active: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._template_id = template.id
        self.setObjectName("templateCardActive" if active else "templateCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(300, 140)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        title_row = QHBoxLayout()
        title_label = QLabel(template.name)
        title_label.setWordWrap(True)
        title_label.setStyleSheet("font-size:14px; font-weight:700; color:#22303F; border:none; background:transparent;")
        title_row.addWidget(title_label, 1)
        if active:
            badge = QLabel("AKTIF")
            badge.setStyleSheet(
                "background:#EE6C4D; color:#FFFFFF; border:none; border-radius:8px; "
                "padding:2px 8px; font-size:9px; font-weight:700;"
            )
            title_row.addWidget(badge, 0, Qt.AlignTop)
        layout.addLayout(title_row)

        preview_frame = self._build_preview(template)
        layout.addWidget(preview_frame, 1)

    def _build_preview(self, template: TemplateDefinition) -> QFrame:
        from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QWidget

        frame = QFrame()
        frame.setObjectName("templatePreview")

        grid = QGridLayout(frame)
        grid.setContentsMargins(10, 8, 10, 8)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(2)
        grid.setAlignment(Qt.AlignTop)

        categories = template.categories
        total = len(categories)
        mid = (total + 1) // 2  # Balanced split: left column gets ceil(total / 2)

        for index, col in enumerate(categories, start=1):
            lbl_text = _category_label(col)

            # Each item: a row widget with number label + text label for perfect alignment
            row_widget = QWidget()
            row_widget.setStyleSheet("background:transparent;")
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(4)

            num_label = QLabel(f"{index}.")
            num_label.setStyleSheet(
                "font-size:11.5px; font-weight:700; color:#3D5A80; "
                "border:none; background:transparent;"
            )
            num_label.setAlignment(Qt.AlignTop)

            text_label = QLabel(lbl_text)
            text_label.setWordWrap(True)
            text_label.setAlignment(Qt.AlignTop)
            text_label.setStyleSheet(
                "font-size:11.5px; color:#22303F; border:none; background:transparent;"
            )
            text_label.setSizePolicy(text_label.sizePolicy().horizontalPolicy(), QSizePolicy.Preferred)

            row_layout.addWidget(num_label, 0)
            row_layout.addWidget(text_label, 1)

            if index <= mid:
                row = index - 1
                col_idx = 0
            else:
                row = index - mid - 1
                col_idx = 1
            grid.addWidget(row_widget, row, col_idx)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        return frame

    def mousePressEvent(self, event) -> None:
        self.selected.emit(self._template_id)
        super().mousePressEvent(event)


class _CardsContainer(QWidget):
    """QWidget that keeps all TemplateCards at an equal height on resize."""

    def _cards(self) -> list[TemplateCard]:
        cards: list[TemplateCard] = []
        layout = self.layout()
        if layout is None:
            return cards
        for i in range(layout.count()):
            widget = layout.itemAt(i).widget()
            if isinstance(widget, TemplateCard):
                cards.append(widget)
        return cards

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        cards = self._cards()
        if not cards:
            return
        target = max(card.sizeHint().height() for card in cards)
        for card in cards:
            if card.height() != target:
                card.setFixedHeight(target)


class DashboardPage(QWidget):
    template_changed = Signal(str)
    import_template_requested = Signal()
    delete_template_requested = Signal(str)

    def __init__(
        self,
        employee_repository: EmployeeRepository,
        signer_repository: SignerRepository,
        holiday_repository: HolidayRepository,
        leave_repository: LeaveRepository,
        app_settings_repository: AppSettingsRepository,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.employee_repository = employee_repository
        self.signer_repository = signer_repository
        self.holiday_repository = holiday_repository
        self.leave_repository = leave_repository
        self.template_registry = TemplateRegistry(app_settings_repository)

        layout = QVBoxLayout(self)

        layout.addWidget(
            PageHeader("Dashboard", "Aplikasi Pembuat Laporan Kegiatan Bulanan Farmasi")
        )

        layout.addWidget(self._create_guide_group())
        layout.addWidget(self._create_template_group())
        layout.addWidget(self._create_summary_group())
        layout.addLayout(self._create_shortcut_buttons())

        layout.addStretch()

    def _create_guide_group(self) -> QGroupBox:
        group_box = QGroupBox("Langkah Penggunaan")

        layout = QVBoxLayout(group_box)
        for step in WORKFLOW_STEPS:
            layout.addWidget(QLabel(step))

        return group_box

    def _create_template_group(self) -> QGroupBox:
        group_box = QGroupBox("Template Laporan")

        layout = QVBoxLayout(group_box)

        header_row = QHBoxLayout()
        self.template_caption = QLabel("Pilih template laporan:")
        self.template_caption.setStyleSheet(
            "font-size:12px; font-weight:600; color:#3D5A80; border:none; background:transparent;"
        )
        header_row.addWidget(self.template_caption, 1)
        self.import_template_button = QPushButton("Impor Template…")
        self.import_template_button.setToolTip("Mengimpor template laporan .docx kustom")
        self.delete_template_button = QPushButton("Hapus Template")
        self.delete_template_button.setToolTip("Menghapus template impor beserta file .docx sumbernya")
        self.delete_template_button.setEnabled(False)
        header_row.addWidget(self.import_template_button)
        header_row.addWidget(self.delete_template_button)
        layout.addLayout(header_row)

        self._cards_container = _CardsContainer()
        self._cards_layout = QHBoxLayout(self._cards_container)
        self._cards_layout.setContentsMargins(0, 0, 0, 0)
        self._cards_layout.setSpacing(12)

        cards_scroll = QScrollArea()
        cards_scroll.setWidgetResizable(True)
        cards_scroll.setWidget(self._cards_container)
        cards_scroll.setFixedHeight(210)
        cards_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        cards_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        layout.addWidget(cards_scroll)

        self.import_template_button.clicked.connect(self.import_template_requested.emit)
        self.delete_template_button.clicked.connect(self._request_delete_template)

        self._active_template_id: str = ""

        return group_box

    def _request_delete_template(self) -> None:
        if self._active_template_id:
            self.delete_template_requested.emit(self._active_template_id)

    def _build_template_cards(self, active_id: str) -> None:
        self._active_template_id = active_id
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        for template in self.template_registry.all():
            card = TemplateCard(template, active=template.id == active_id)
            card.selected.connect(self._on_template_changed)
            self._cards_layout.addWidget(card)
        self._cards_layout.addStretch()
        self._update_delete_button_state()

    def _update_delete_button_state(self) -> None:
        self.delete_template_button.setEnabled(
            self._active_template_id is not None and self._active_template_id.startswith("imported_")
        )

    def _on_template_changed(self, template_id: str) -> None:
        if not template_id:
            return
        self._active_template_id = template_id
        self.template_changed.emit(template_id)
        self._update_delete_button_state()
        self._build_template_cards(template_id)

    def _create_summary_group(self) -> QGroupBox:
        group_box = QGroupBox("Ringkasan Data")

        form_layout = QFormLayout(group_box)

        self.employee_count_label = QLabel("-")
        self.signer_count_label = QLabel("-")
        self.holiday_count_label = QLabel("-")
        self.leave_count_label = QLabel("-")

        form_layout.addRow(QLabel("Jumlah Pegawai Terdaftar"), self.employee_count_label)
        form_layout.addRow(QLabel("Jumlah Penandatangan Terdaftar"), self.signer_count_label)
        form_layout.addRow(QLabel("Jumlah Hari Libur Tersimpan"), self.holiday_count_label)
        form_layout.addRow(QLabel("Jumlah Data Cuti Tersimpan"), self.leave_count_label)

        return group_box

    def _create_shortcut_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.go_settings_button = QPushButton("Buka Settings")
        self.go_input_button = QPushButton("Buka Input")

        buttons_layout.addWidget(self.go_settings_button)
        buttons_layout.addWidget(self.go_input_button)
        buttons_layout.addStretch()

        return buttons_layout

    def refresh_summary(self) -> None:
        self._build_template_cards(self.template_registry.get_active().id)
        self.employee_count_label.setText(str(len(self.employee_repository.get_all())))
        self.signer_count_label.setText(str(len(self.signer_repository.get_all())))
        self.holiday_count_label.setText(str(len(self.holiday_repository.get_all())))
        self.leave_count_label.setText(str(len(self.leave_repository.get_all())))
