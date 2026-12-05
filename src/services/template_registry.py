"""Template registry: per-template layout config, built-in definitions,
persistence for user-imported templates, and .docx structure detection.

A TemplateDefinition fully describes how a report template is laid out so the
activity table UI, HTML preview, totals, and DOCX/PDF generation can all work
from one source of truth instead of hardcoded column indices.
"""

import hashlib
import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from docx import Document

from services.app_settings_repository import AppSettingsRepository
from utils.app_paths import TEMPLATE_DIR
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
            "MONITORING SUHU DAN KELEMBABAN",
            "MONITORING SUHU",
            "SUHU DAN KELEMBAPAN",
            "SUHU DAN KELEMBABAN",
            "SUHU KELEMBAPAN",
            "SUHU",
        ),
    ),
    "rincian_pemakaian_obat": CategoryInfo(
        label="Rincian Pemakaian Obat",
        header="MEMBUAT RINCIAN PEMAKAIAN OBAT DAN BIAYA",
        tooltip="MEMBUAT RINCIAN PEMAKAIAN OBAT DAN BIAYA",
        aliases=("MEMBUAT RINCIAN PEMAKAIAN OBAT DAN BIAYA", "RINCIAN PEMAKAIAN OBAT"),
    ),
    "menerima_memeriksa_perbekalan_fpo": CategoryInfo(
        label="Terima & Periksa Perbekalan (FPO)",
        header="MENERIMA &MEMERIKSA PERBEKALAN FARMASI (FPO)",
        tooltip="MENERIMA &MEMERIKSA PERBEKALAN FARMASI (FPO)",
        aliases=(
            "MENERIMA MEMERIKSA PERBEKALAN FARMASI FPO",
            "MENERIMA DAN MEMERIKSA PERBEKALAN",
            "MENERIMA MEMERIKSA PERBEKALAN",
            "MENERIMA MEMERIKSA PERBEKALAN FARMASI",
        ),
    ),
    "menyimpan_perbekalan": CategoryInfo(
        label="Menyimpan Perbekalan",
        header="MENYIMPAN PERBEKALAN FARMASI",
        tooltip="MENYIMPAN PERBEKALAN FARMASI",
        aliases=("MENYIMPAN PERBEKALAN FARMASI", "MENYIMPAN PERBEKALAN"),
    ),
    "mendistribusikan_perbekalan": CategoryInfo(
        label="Mendistribusikan Perbekalan",
        header="MENDISTRIBUSIKAN PERBEKALAN FARMASI",
        tooltip="MENDISTRIBUSIKAN PERBEKALAN FARMASI",
        aliases=("MENDISTRIBUSIKAN PERBEKALAN FARMASI", "MENDISTRIBUSIKAN PERBEKALAN", "DISTRIBUSI PERBEKALAN"),
    ),
    "serah_terima_stok_narkotika": CategoryInfo(
        label="Serah Terima Stok Narkotika",
        header="SERAH TERIMA KESESUAIAN STOK NARKOTIKA PSIKOTROPIKA",
        tooltip="SERAH TERIMA KESESUAIAN STOK NARKOTIKA PSIKOTROPIKA",
        aliases=(
            "SERAH TERIMA KESESUAIAN STOK NARKOTIKA PSIKOTROPIKA",
            "SERAH TERIMA STOK NARKOTIKA PSIKOTROPIKA",
            "SERAH TERIMA STOK NARKOTIKA",
            "SERAH TERIMA KESESUAIAN STOK NARKOTIKA",
        ),
    ),
    "pengembangan_kompetensi": CategoryInfo(
        label="Pengembangan Kompetensi",
        header="PENGEMBANGAN KOMPETENSI",
        tooltip="PENGEMBANGAN KOMPETENSI",
        aliases=("PENGEMBANGAN KOMPETENSI", "PENGEMBANGAN KOMPTENSI"),
    ),
    "terima_simpan_perbekalan_fpo": CategoryInfo(
        label="Terima & Simpan Perbekalan (FPO)",
        header="MENERIMA &MENYIMPAN PERBEKALAN FARMASI (FPO)",
        tooltip="MENERIMA &MENYIMPAN PERBEKALAN FARMASI (FPO)",
        aliases=(
            "MENERIMA MENYIMPAN PERBEKALAN FARMASI FPO",
            "MENERIMA DAN MENYIMPAN PERBEKALAN FPO",
            "TERIMA SIMPAN PERBEKALAN",
            "MENERIMA MENYIMPAN PERBEKALAN",
        ),
    ),
}


@dataclass(frozen=True)
class CategoryColumn:
    column_index: int
    key: str
    label: str = ""  # optional display label overriding the catalog default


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
    description: str = ""
    # Institution identity used by the HTML preview body/signature block so
    # no hospital name is hardcoded inside UI code.
    institution_name: str = "RSUD dr. Adhyatma, MPH"
    institution_region: str = "Provinsi Jawa Tengah"
    signing_city: str = "Semarang"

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
    description="Laporan kegiatan bulanan farmasi dengan 6 kolom kategori (default).",
)

TIPE_2_TEMPLATE_ID = "surat_keterangan_tipe_2"

TIPE_2_TEMPLATE = TemplateDefinition(
    id=TIPE_2_TEMPLATE_ID,
    name="Surat Keterangan Tipe 2",
    template_path=resource_path("templates/TEMPLATE_SURAT_KETERANGAN_TIPE 2.docx"),
    output_prefix="Surat_Keterangan_Tipe_2",
    categories=(
        CategoryColumn(column_index=1, key="resep_individual"),
        CategoryColumn(column_index=2, key="rincian_pemakaian_obat"),
        CategoryColumn(column_index=3, key="menerima_memeriksa_perbekalan_fpo"),
        CategoryColumn(column_index=4, key="menyimpan_perbekalan"),
        CategoryColumn(column_index=5, key="mendistribusikan_perbekalan"),
        CategoryColumn(column_index=6, key="monitoring_suhu_kelembaban"),
        CategoryColumn(column_index=7, key="serah_terima_stok_narkotika"),
        CategoryColumn(column_index=8, key="pengembangan_kompetensi"),
    ),
    group_headers=(
        ("TGL", 1),
        ("JUMLAH KEGIATAN PENYIAPAN PELAYANAN FARMASI KLINIK", 2),
        ("JUMLAH KEGIATAN PENGELOLAAN PERBEKALAN FARMASI", 6),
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
    description="Surat Keterangan yang juga memuat tabel 8 kolom aktivitas farmasi (penyiapan + pengelolaan perbekalan).",
)

TIPE_3_TEMPLATE_ID = "surat_keterangan_tipe_3"

TIPE_3_TEMPLATE = TemplateDefinition(
    id=TIPE_3_TEMPLATE_ID,
    name="Surat Keterangan Tipe 3",
    template_path=resource_path("templates/TEMPLATE_SURAT_KETERANGAN_TIPE 3.docx"),
    output_prefix="Surat_Keterangan_Tipe_3",
    categories=(
        CategoryColumn(column_index=1, key="resep_individual"),
        CategoryColumn(column_index=2, key="terima_simpan_perbekalan_fpo"),
        CategoryColumn(column_index=3, key="monitoring_suhu_kelembaban"),
        CategoryColumn(column_index=4, key="serah_terima_stok_narkotika"),
        CategoryColumn(column_index=5, key="pengembangan_kompetensi"),
    ),
    group_headers=(
        ("TGL", 1),
        ("JUMLAH KEGIATAN PENYIAPAN PELAYANAN FARMASI KLINIK", 1),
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
    description="Surat Keterangan ringkas dengan tabel 5 kolom kegiatan farmasi.",
)

KOMPETENSI_TEMPLATE_ID = "laporan_kegiatan_farmasi_kompetensi"

KOMPETENSI_TEMPLATE = TemplateDefinition(
    id=KOMPETENSI_TEMPLATE_ID,
    name="Laporan Kegiatan Farmasi + Pengembangan Kompetensi",
    template_path=resource_path("templates/laporan_kegiatan_farmasi_kompetensi.docx"),
    output_prefix="Laporan_Kegiatan_Farmasi_Kompetensi",
    categories=(
        CategoryColumn(column_index=1, key="resep_individual"),
        CategoryColumn(column_index=2, key="unit_dose_dispensing"),
        CategoryColumn(column_index=3, key="menerima_menyimpan_perbekalan"),
        CategoryColumn(column_index=4, key="cek_stok_narkotika_oot"),
        CategoryColumn(column_index=5, key="monitoring_trolly_emergency"),
        CategoryColumn(column_index=6, key="monitoring_suhu_kelembaban"),
        CategoryColumn(column_index=7, key="pengembangan_kompetensi"),
    ),
    group_headers=(
        ("TGL", 1),
        ("JUMLAH KEGIATAN PENYIAPAN PELAYANAN FARMASI KLINIK", 2),
        ("JUMLAH KEGIATAN PENGELOLAAN PERBEKALAN FARMASI", 5),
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
    description="Laporan kegiatan bulanan farmasi default dengan tambahan kolom Pengembangan Kompetensi.",
)

BUILTIN_TEMPLATES: tuple[TemplateDefinition, ...] = (
    BUILTIN_TEMPLATE,
    TIPE_2_TEMPLATE,
    TIPE_3_TEMPLATE,
    KOMPETENSI_TEMPLATE,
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
        "categories": [[column.column_index, column.key, column.label] for column in definition.categories],
        "group_headers": [[header, span] for header, span in definition.group_headers],
        "kop": list(definition.kop),
        "kop_sub": list(definition.kop_sub),
        "font_family": definition.font_family,
        "description": definition.description,
        "institution_name": definition.institution_name,
        "institution_region": definition.institution_region,
        "signing_city": definition.signing_city,
    }


def _definition_categories_from(item: dict) -> tuple[CategoryColumn, ...]:
    categories: list[CategoryColumn] = []
    for entry in item.get("categories", []):
        try:
            index, key = int(entry[0]), str(entry[1])
        except (TypeError, ValueError, IndexError):
            continue
        label = str(entry[2]) if len(entry) > 2 and entry[2] else ""
        categories.append(CategoryColumn(column_index=index, key=key, label=label))
    return tuple(categories)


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
        categories=_definition_categories_from(item),
        group_headers=tuple((str(header), int(span)) for header, span in item.get("group_headers", [])),
        kop=tuple(item.get("kop", [])),
        kop_sub=tuple(item.get("kop_sub", [])),
        font_family=str(item.get("font_family", "Times New Roman")),
        description=str(item.get("description", "")),
        institution_name=str(item.get("institution_name", "RSUD dr. Adhyatma, MPH")),
        institution_region=str(item.get("institution_region", "Provinsi Jawa Tengah")),
        signing_city=str(item.get("signing_city", "Semarang")),
    )


class TemplateRegistry:
    """Access to built-in + user-imported template definitions."""

    def __init__(self, settings: AppSettingsRepository) -> None:
        self._settings = settings

    @property
    def builtin(self) -> TemplateDefinition:
        return BUILTIN_TEMPLATE

    def all(self) -> list[TemplateDefinition]:
        return [*BUILTIN_TEMPLATES, *self.load_imported()]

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
        previous = next((item for item in self.load_imported() if item.id == definition.id), None)
        if (
            previous is not None
            and previous.template_path != definition.template_path
            and previous.template_path.parent == TEMPLATE_DIR
            and previous.template_path.exists()
        ):
            # Re-import replaced this entry; drop its now-orphaned stored copy
            # and the generated thumbnail that sits beside it.
            for stale_path in (
                previous.template_path,
                previous.template_path.with_suffix(".png"),
            ):
                try:
                    stale_path.unlink()
                except OSError:
                    pass

        imported = [item for item in self.load_imported() if item.id != definition.id]
        imported.append(definition)
        data = [_definition_to_dict(item) for item in imported]
        self._settings.set(IMPORTED_TEMPLATES_KEY, json.dumps(data, ensure_ascii=False))

    def duplicate(self, definition: TemplateDefinition, new_name: str = "") -> TemplateDefinition:
        """Create an editable copy of a template (built-in or imported).

        The source .docx is copied into the app's template folder (with a
        " - Salinan" suffix) so the copy can be modified/deleted independently
        and frozen builds stay read-only. The new definition is saved as an
        imported template but is NOT activated.
        """
        source = Path(definition.template_path)
        if not source.exists():
            raise TemplateImportError("File sumber template tidak ditemukan.")

        target = _store_docx_in_app_dir(source, stem_hint=f"{source.stem} - Salinan")

        slug = re.sub(r"[^A-Za-z0-9_]+", "_", target.stem).strip("_") or "template"
        digest = hashlib.md5(str(target).encode("utf-8")).hexdigest()[:6]

        copied = TemplateDefinition(
            id=f"imported_{slug}_{digest}",
            name=new_name.strip() or f"Salinan {definition.name}",
            template_path=target,
            output_prefix=definition.output_prefix or slug,
            table_index=definition.table_index,
            header_row_count=definition.header_row_count,
            data_row_count=definition.data_row_count,
            total_row_is_last=definition.total_row_is_last,
            date_column_index=definition.date_column_index,
            categories=definition.categories,
            group_headers=definition.group_headers,
            kop=definition.kop,
            kop_sub=definition.kop_sub,
            font_family=definition.font_family,
            description=definition.description,
            institution_name=definition.institution_name,
            institution_region=definition.institution_region,
            signing_city=definition.signing_city,
        )
        self.save_imported(copied)
        return copied

    def delete_imported(self, template_id: str) -> None:
        imported = [item for item in self.load_imported() if item.id != template_id]
        data = [_definition_to_dict(item) for item in imported]
        self._settings.set(IMPORTED_TEMPLATES_KEY, json.dumps(data, ensure_ascii=False))


def _normalize(text: str) -> str:
    # Collapse every run of non-alphanumerics to a single space, then trim so
    # stray separators (e.g. ")" in "(FPO)") don't leave a trailing space that
    # breaks exact alias matching.
    return re.sub(r"[^a-z0-9]+", " ", text.strip().lower()).strip()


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
    group_headers: tuple[tuple[str, int], ...] = ()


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

    group_headers = _detect_group_headers(table, header_row_count, total_columns)

    return DetectionResult(
        table_index=table_index,
        date_column_index=date_column_index,
        header_row_count=header_row_count,
        data_row_count=data_row_count,
        total_row_is_last=total_row_is_last,
        total_columns=total_columns,
        columns=tuple(columns),
        group_headers=group_headers,
    )


def _detect_group_headers(
    table,
    header_row_count: int,
    total_columns: int,
) -> tuple[tuple[str, int], ...]:
    """Reconstruct the merged group-header row (the one above the category
    headers) so imported templates render the same two-row table header as
    the built-in ones. Returns (label, span) per grid segment; empty when the
    layout has a single header row."""
    if header_row_count < 2:
        return ()

    group_row = table.rows[header_row_count - 2]
    groups: list[tuple[str, int]] = []
    segment_cell = None
    segment_start = 0

    for column_index in range(total_columns):
        cell = group_row.cells[column_index]
        if segment_cell is None:
            segment_cell = cell._tc
            segment_start = column_index
        elif cell._tc is segment_cell:
            continue  # same merged cell, extend span
        else:
            text = _cell_text(group_row.cells[segment_start]) or f"Kolom {segment_start + 1}"
            groups.append((text, column_index - segment_start))
            segment_cell = cell._tc
            segment_start = column_index

    if segment_cell is not None:
        text = _cell_text(group_row.cells[segment_start]) or f"Kolom {segment_start + 1}"
        groups.append((text, total_columns - segment_start))

    return tuple(groups)


def _store_docx_in_app_dir(source: Path, stem_hint: str = "") -> Path:
    """Copy a .docx into the app's own template folder and return the copy.

    Imported/copied templates reference this internal copy instead of the
    original file, so moving or deleting the original never breaks them (and
    frozen builds never write next to bundled assets). Collisions are resolved
    with a " (2)", " (3)" ... suffix.
    """
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    base_stem = stem_hint.strip() or source.stem
    target = TEMPLATE_DIR / f"{base_stem}{source.suffix}"
    counter = 2
    while target.exists():
        target = TEMPLATE_DIR / f"{base_stem} ({counter}){source.suffix}"
        counter += 1
    shutil.copy2(source, target)
    return target


def build_imported_definition(
    docx_path: Path,
    name: str,
    detection: DetectionResult,
    selected_keys: list[tuple[int, str | None, str | None]] | list[tuple[int, str | None]],
) -> TemplateDefinition:
    """Assemble a TemplateDefinition from an import; None keys are skipped.
    Each entry may be ``(column_index, key)`` or ``(column_index, key, label)``
    where an optional label overrides the catalog's default display name.

    The source .docx is copied into the app data dir; the stored definition
    points at that copy. The id digest is derived from the ORIGINAL path, so
    re-importing the same file replaces the previous entry instead of piling
    up duplicates.
    """
    categories: list[CategoryColumn] = []
    for entry in selected_keys:
        column_index, key = int(entry[0]), entry[1]
        if not key:
            continue
        label = str(entry[2]) if len(entry) > 2 and entry[2] else ""
        categories.append(CategoryColumn(column_index=column_index, key=key, label=label))

    source = Path(docx_path)
    slug = re.sub(r"[^A-Za-z0-9_]+", "_", source.stem).strip("_") or "template"
    digest = hashlib.md5(str(source).encode("utf-8")).hexdigest()[:6]
    stored_path = _store_docx_in_app_dir(source)

    return TemplateDefinition(
        id=f"imported_{slug}_{digest}",
        name=name.strip() or source.stem,
        template_path=stored_path,
        output_prefix=slug,
        table_index=detection.table_index,
        header_row_count=detection.header_row_count,
        data_row_count=detection.data_row_count,
        total_row_is_last=detection.total_row_is_last,
        date_column_index=detection.date_column_index,
        categories=tuple(categories),
        group_headers=detection.group_headers or (),
    )
