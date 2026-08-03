"""Template registry: per-template layout config, built-in definitions,
persistence for user-imported templates, and .docx structure detection.

A TemplateDefinition fully describes how a report template is laid out so the
activity table UI, HTML preview, totals, and DOCX/PDF generation can all work
from one source of truth instead of hardcoded column indices.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document

from services.app_settings_repository import AppSettingsRepository
from utils.resources import resource_path


class TemplateImportError(Exception):
    """Raised when a candidate .docx cannot be turned into a template."""


@dataclass(frozen=True)
class CategoryInfo:
    label: str
    header: str
    tooltip: str
    aliases: tuple[str, ...]


# Known activity categories. Aliases are used to recognize a column header
# when importing a custom template (matched after normalization: lowercase,
# non-alphanumerics collapsed to spaces).
CATEGORY_CATALOG: dict[str, CategoryInfo] = {
    "resep_individual": CategoryInfo(
        label="Resep Individual",
        header="RESEP INDIVIDUAL",
        tooltip="RESEP INDIVIDUAL",
        aliases=("RESEP INDIVIDUAL", "RESEP INDIV", "RESEP"),
    ),
    "unit_dose_dispensing": CategoryInfo(
        label="UDD",
        header="UNIT DOSE DISPENSING",
        tooltip="UNIT DOSE DISPENSING",
        aliases=("UDD", "UNIT DOSE DISPENSING", "UNIT DOSE"),
    ),
    "menerima_menyimpan_perbekalan": CategoryInfo(
        label="Terima & Simpan Perbekalan",
        header="MENERIMA DAN MENYIMPAN PERBEKALAN FARMASI",
        tooltip="MENERIMA DAN MENYIMPAN PERBEKALAN FARMASI",
        aliases=(
            "MENERIMA DAN MENYIMPAN PERBEKALAN FARMASI",
            "MENERIMA DAN MENYIMPAN PERBEKALAN",
            "TERIMA DAN SIMPAN PERBEKALAN",
            "TERIMA & SIMPAN PERBEKALAN",
        ),
    ),
    "cek_stok_narkotika_oot": CategoryInfo(
        label="Cek Stok Narkotika & OOT",
        header="CEK STOK NARKOTIKA, PSIKOTROPIKA, DAN OOT",
        tooltip="CEK STOK NARKOTIKA, PSIKOTROPIKA, DAN OOT",
        aliases=(
            "CEK STOK NARKOTIKA PSIKOTROPIKA DAN OOT",
            "CEK STOK NARKOTIKA DAN OOT",
            "CEK STOK NARKOTIKA",
            "NARKOTIKA PSIKOTROPIKA",
            "NARKOTIKA",
        ),
    ),
    "monitoring_trolly_emergency": CategoryInfo(
        label="Trolly Emergency",
        header="PENGGANTIAN DAN MONITORING TROLLY EMERGENCY",
        tooltip="PENGGANTIAN DAN MONITORING TROLLY EMERGENCY",
        aliases=(
            "PENGGANTIAN DAN MONITORING TROLLY EMERGENCY",
            "MONITORING TROLLY EMERGENCY",
            "TROLLY EMERGENCY",
            "TROLLEY EMERGENCY",
            "TROLLY",
        ),
    ),
    "monitoring_suhu_kelembaban": CategoryInfo(
        label="Monitoring Suhu",
        header="MONITORING SUHU DAN KELEMBAPAN",
        tooltip="MONITORING SUHU DAN KELEMBAPAN",
        aliases=(
            "MONITORING SUHU DAN KELEMBAPAN",
            "MONITORING SUHU",
            "SUHU DAN KELEMBAPAN",
            "SUHU KELEMBAPAN",
            "SUHU",
        ),
    ),
}


@dataclass(frozen=True)
class CategoryColumn:
    column_index: int
    key: str


@dataclass(frozen=True)
class TemplateDefinition:
    id: str
    name: str
    template_path: Path
    output_prefix: str
    table_index: int = 0
    header_row_count: int = 2
    data_row_count: int = 31
    total_row_is_last: bool = True
    date_column_index: int = 0
    categories: tuple[CategoryColumn, ...] = ()
    group_headers: tuple[tuple[str, int], ...] = ()
    kop: tuple[str, ...] = ()
    kop_sub: tuple[str, ...] = ()
    font_family: str = "Times New Roman"

    def category_keys(self) -> tuple[str, ...]:
        return tuple(column.key for column in self.categories)


BUILTIN_TEMPLATE_ID = "laporan_kegiatan_farmasi"

BUILTIN_TEMPLATE = TemplateDefinition(
    id=BUILTIN_TEMPLATE_ID,
    name="Laporan Kegiatan Farmasi (Default)",
    template_path=resource_path("templates/laporan_kegiatan_farmasi.docx"),
    output_prefix="Laporan_Kegiatan_Farmasi",
    categories=(
        CategoryColumn(column_index=1, key="resep_individual"),
        CategoryColumn(column_index=2, key="unit_dose_dispensing"),
        CategoryColumn(column_index=3, key="menerima_menyimpan_perbekalan"),
        CategoryColumn(column_index=4, key="cek_stok_narkotika_oot"),
        CategoryColumn(column_index=5, key="monitoring_trolly_emergency"),
        CategoryColumn(column_index=6, key="monitoring_suhu_kelembaban"),
    ),
    group_headers=(
        ("TGL", 1),
        ("JUMLAH KEGIATAN PENYIAPAN PELAYANAN FARMASI KLINIK", 2),
        ("JUMLAH KEGIATAN PENGELOLAAN PERBEKALAN FARMASI", 4),
    ),
    kop=(
        "PEMERINTAH PROVINSI JAWA TENGAH",
        "DINAS KESEHATAN",
        "RUMAH SAKIT UMUM DAERAH dr. ADHYATMA, MPH",
    ),
    kop_sub=(
        "Jalan Walisongo Km. 8.5 Nomor 137, Kota Semarang, Jawa Tengah, Kode Pos 50185 "
        "Telepon 024-7605378, 7605297, Faksimile 024-7604398",
        "Laman https://rsadhyatma.jatengprov.go.id, Pos el rsadhyatma@jatengprov.go.id",
    ),
)

IMPORTED_TEMPLATES_KEY = "imported_templates"
ACTIVE_TEMPLATE_KEY = "active_template_id"


def _definition_to_dict(definition: TemplateDefinition) -> dict:
    return {
        "id": definition.id,
        "name": definition.name,
        "template_path": str(definition.template_path),
        "output_prefix": definition.output_prefix,
        "table_index": definition.table_index,
        "header_row_count": definition.header_row_count,
        "data_row_count": definition.data_row_count,
        "total_row_is_last": definition.total_row_is_last,
        "date_column_index": definition.date_column_index,
        "categories": [[column.column_index, column.key] for column in definition.categories],
        "group_headers": [[header, span] for header, span in definition.group_headers],
        "kop": list(definition.kop),
        "kop_sub": list(definition.kop_sub),
        "font_family": definition.font_family,
    }


def _definition_from_dict(item: dict) -> TemplateDefinition:
    return TemplateDefinition(
        id=str(item["id"]),
        name=str(item["name"]),
        template_path=Path(item["template_path"]),
        output_prefix=str(item["output_prefix"]),
        table_index=int(item.get("table_index", 0)),
        header_row_count=int(item.get("header_row_count", 2)),
        data_row_count=int(item.get("data_row_count", 31)),
        total_row_is_last=bool(item.get("total_row_is_last", True)),
        date_column_index=int(item.get("date_column_index", 0)),
        categories=tuple(
            CategoryColumn(column_index=int(index), key=str(key))
            for index, key in item.get("categories", [])
        ),
        group_headers=tuple((str(header), int(span)) for header, span in item.get("group_headers", [])),
        kop=tuple(item.get("kop", [])),
        kop_sub=tuple(item.get("kop_sub", [])),
        font_family=str(item.get("font_family", "Times New Roman")),
    )


class TemplateRegistry:
    """Access to built-in + user-imported template definitions."""

    def __init__(self, settings: AppSettingsRepository) -> None:
        self._settings = settings

    @property
    def builtin(self) -> TemplateDefinition:
        return BUILTIN_TEMPLATE

    def all(self) -> list[TemplateDefinition]:
        return [BUILTIN_TEMPLATE, *self.load_imported()]

    def load_imported(self) -> list[TemplateDefinition]:
        raw = self._settings.get(IMPORTED_TEMPLATES_KEY)
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return []

        definitions: list[TemplateDefinition] = []
        for item in data:
            try:
                definitions.append(_definition_from_dict(item))
            except (TypeError, KeyError, ValueError):
                continue
        return definitions

    def get(self, template_id: str) -> TemplateDefinition | None:
        for definition in self.all():
            if definition.id == template_id:
                return definition
        return None

    def get_active(self) -> TemplateDefinition:
        template_id = self._settings.get(ACTIVE_TEMPLATE_KEY)
        definition = self.get(template_id) if template_id else None
        return definition or BUILTIN_TEMPLATE

    def set_active(self, template_id: str) -> None:
        if self.get(template_id) is None:
            return
        self._settings.set(ACTIVE_TEMPLATE_KEY, template_id)

    def save_imported(self, definition: TemplateDefinition) -> None:
        imported = [item for item in self.load_imported() if item.id != definition.id]
        imported.append(definition)
        data = [_definition_to_dict(item) for item in imported]
        self._settings.set(IMPORTED_TEMPLATES_KEY, json.dumps(data, ensure_ascii=False))

    def delete_imported(self, template_id: str) -> None:
        imported = [item for item in self.load_imported() if item.id != template_id]
        data = [_definition_to_dict(item) for item in imported]
        self._settings.set(IMPORTED_TEMPLATES_KEY, json.dumps(data, ensure_ascii=False))


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.strip().lower())


def match_category_key(header: str) -> str | None:
    normalized = _normalize(header)
    if not normalized:
        return None
    for key, info in CATEGORY_CATALOG.items():
        for alias in info.aliases:
            if normalized == _normalize(alias):
                return key
    return None


@dataclass(frozen=True)
class DetectedCategory:
    column_index: int
    header: str
    key: str | None


@dataclass(frozen=True)
class DetectionResult:
    table_index: int
    date_column_index: int
    header_row_count: int
    data_row_count: int
    total_row_is_last: bool
    total_columns: int
    columns: tuple[DetectedCategory, ...]


def _cell_text(cell) -> str:
    return (cell.text or "").strip()


def detect_template(docx_path: Path) -> DetectionResult:
    """Heuristically describe the activity table layout of a candidate .docx.

    The result still needs human review (see TemplateImportDialog) because
    header->category mapping can only be guessed from known aliases.
    """
    if not docx_path.exists():
        raise TemplateImportError(f"File tidak ditemukan: {docx_path}")

    try:
        document = Document(str(docx_path))
    except Exception as error:
        raise TemplateImportError(f"Bukan file Word (.docx) yang valid: {error}") from error

    if not document.tables:
        raise TemplateImportError("Template tidak memiliki tabel.")

    # The activity table is usually the widest one in the document.
    table_index = max(range(len(document.tables)), key=lambda i: len(document.tables[i].columns))
    table = document.tables[table_index]
    total_columns = len(table.columns)

    # Date column: the column holding sequential day numbers (1..31). A
    # category column pre-filled with "0" placeholders also contains digits,
    # so a single distinct value (e.g. only "0") disqualifies it; among
    # qualifying columns prefer the most day-like one, leftmost on ties.
    date_column_index = 0
    best_score = (-1, -1)
    for column_index in range(total_columns):
        numeric = 0
        distinct_values: set[str] = set()
        for row in table.rows:
            text = _cell_text(row.cells[column_index])
            if text.isdigit():
                numeric += 1
                distinct_values.add(text)
        if numeric == 0 or len(distinct_values) < 2:
            continue
        score = (numeric, -column_index)
        if score > best_score:
            best_score = score
            date_column_index = column_index

    # Header region ends at the first data row (date column holds a digit).
    header_row_count = 2
    for row_index, row in enumerate(table.rows):
        if _cell_text(row.cells[date_column_index]).isdigit():
            header_row_count = row_index
            break

    # Consecutive data rows following the header region.
    data_row_count = 0
    for row_index in range(header_row_count, len(table.rows)):
        if _cell_text(table.rows[row_index].cells[date_column_index]).isdigit():
            data_row_count += 1
        else:
            break
    if data_row_count <= 0:
        data_row_count = 31

    last_text = _cell_text(table.rows[-1].cells[date_column_index])
    total_row_is_last = last_text.upper().startswith("TOTAL") or (
        len(table.rows) - header_row_count - data_row_count == 1
    )

    # Category headers come from the last header row.
    header_cells = table.rows[header_row_count - 1].cells
    columns: list[DetectedCategory] = []
    for column_index in range(total_columns):
        if column_index == date_column_index:
            continue
        header = _cell_text(header_cells[column_index])
        columns.append(
            DetectedCategory(
                column_index=column_index,
                header=header or f"Kolom {column_index + 1}",
                key=match_category_key(header),
            )
        )

    return DetectionResult(
        table_index=table_index,
        date_column_index=date_column_index,
        header_row_count=header_row_count,
        data_row_count=data_row_count,
        total_row_is_last=total_row_is_last,
        total_columns=total_columns,
        columns=tuple(columns),
    )


def build_imported_definition(
    docx_path: Path,
    name: str,
    detection: DetectionResult,
    selected_keys: list[tuple[int, str | None]],
) -> TemplateDefinition:
    """Assemble a TemplateDefinition from an import; None keys are skipped."""
    categories = tuple(
        CategoryColumn(column_index=column_index, key=key)
        for column_index, key in selected_keys
        if key
    )

    slug = re.sub(r"[^A-Za-z0-9_]+", "_", Path(docx_path).stem).strip("_") or "template"
    digest = hashlib.md5(str(docx_path).encode("utf-8")).hexdigest()[:6]

    return TemplateDefinition(
        id=f"imported_{slug}_{digest}",
        name=name.strip() or Path(docx_path).stem,
        template_path=docx_path,
        output_prefix=slug,
        table_index=detection.table_index,
        header_row_count=detection.header_row_count,
        data_row_count=detection.data_row_count,
        total_row_is_last=detection.total_row_is_last,
        date_column_index=detection.date_column_index,
        categories=categories,
    )
