import json
from pathlib import Path

from docx import Document

from services import template_registry
from services.app_settings_repository import AppSettingsRepository
from services.template_registry import (
    BUILTIN_TEMPLATE,
    BUILTIN_TEMPLATES,
    CATEGORY_CATALOG,
    TemplateImportError,
    TemplateRegistry,
    build_imported_definition,
    detect_template,
    match_category_key,
)


def _build_synthetic_template(path: Path) -> None:
    """A .docx with one small table and one wide activity table (day numbers
    in the first column, category headers in the second header row, and a
    TOTAL row at the end)."""
    document = Document()

    # Decoy table: narrower than the activity table, no digits.
    document.add_table(rows=2, cols=2)

    activity = document.add_table(rows=34, cols=7)
    activity.cell(0, 0).text = "TGL"
    activity.cell(0, 1).text = "JUMLAH KEGIATAN PENYIAPAN PELAYANAN FARMASI KLINIK"
    activity.cell(0, 5).text = "JUMLAH KEGIATAN PENGELOLAAN PERBEKALAN FARMASI"

    headers = ["TGL", "RESEP INDIVIDUAL", "UDD", "MENERIMA DAN MENYIMPAN PERBEKALAN FARMASI",
               "CEK STOK NARKOTIKA, PSIKOTROPIKA, DAN OOT", "PENGGANTIAN DAN MONITORING TROLLY EMERGENCY",
               "MONITORING SUHU DAN KELEMBAPAN"]
    for column_index, header in enumerate(headers):
        activity.cell(1, column_index).text = header

    for day in range(1, 32):
        activity.cell(1 + day, 0).text = str(day)
        for column_index in range(1, 7):
            activity.cell(1 + day, column_index).text = "0"

    activity.cell(33, 0).text = "TOTAL"

    document.save(str(path))


def test_builtin_template_covers_current_layout():
    assert BUILTIN_TEMPLATE.id == "laporan_kegiatan_farmasi"
    assert [column.column_index for column in BUILTIN_TEMPLATE.categories] == [1, 2, 3, 4, 5, 6]
    assert BUILTIN_TEMPLATE.header_row_count == 2
    assert BUILTIN_TEMPLATE.data_row_count == 31
    assert BUILTIN_TEMPLATE.total_row_is_last is True
    assert BUILTIN_TEMPLATE.date_column_index == 0
    assert BUILTIN_TEMPLATE.output_prefix == "Laporan_Kegiatan_Farmasi"
    # Group headers cover exactly the date column + category columns.
    assert sum(span for _, span in BUILTIN_TEMPLATE.group_headers) == 1 + len(BUILTIN_TEMPLATE.categories)
    assert len(BUILTIN_TEMPLATE.category_keys()) == 6


def test_builtin_templates_configuration():
    assert {template.id for template in BUILTIN_TEMPLATES} == {
        "laporan_kegiatan_farmasi",
        "surat_keterangan_tipe_2",
        "surat_keterangan_tipe_3",
        "laporan_kegiatan_farmasi_kompetensi",
    }

    tipe_2, tipe_3 = BUILTIN_TEMPLATES[1], BUILTIN_TEMPLATES[2]
    kompetensi = BUILTIN_TEMPLATES[3]

    assert [column.column_index for column in tipe_2.categories] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert len(tipe_2.categories) == 8
    assert [column.column_index for column in tipe_3.categories] == [1, 2, 3, 4, 5]
    assert len(tipe_3.categories) == 5
    assert [column.column_index for column in kompetensi.categories] == [1, 2, 3, 4, 5, 6, 7]
    assert len(kompetensi.categories) == 7

    for template in BUILTIN_TEMPLATES:
        assert template.header_row_count == 2
        assert template.data_row_count == 31
        assert template.total_row_is_last is True
        assert template.date_column_index == 0
        # Every category key used by a template must exist in the catalog so
        # the Activity table and Preview stay KeyError-free.
        for column in template.categories:
            assert column.key in CATEGORY_CATALOG
        # Group headers cover exactly the date column + category columns.
        assert sum(span for _, span in template.group_headers) == 1 + len(template.categories)


def test_category_catalog_has_catalog_entries_for_builtin_keys():
    for key in BUILTIN_TEMPLATE.category_keys():
        assert key in CATEGORY_CATALOG


def test_match_category_key_normalizes_header():
    assert match_category_key(" RESEP INDIVIDUAL  ") == "resep_individual"
    assert match_category_key("UDD") == "unit_dose_dispensing"
    assert match_category_key("Cek Stok Narkotika, Psikotropika, dan OOT") == "cek_stok_narkotika_oot"
    assert match_category_key("Kolom 1") is None


def test_match_category_key_surat_keterangan_variants():
    # Trailing "(PBO)" parens must not leave a stray space, and spelling
    # variants (KELEMBABAN vs KELEMPAPAN, KOMPTENSI vs KOMPETENSI) must map.
    assert match_category_key("MENERIMA &MEMERIKSA PERBEKALAN FARMASI (FPO)") == "menerima_memeriksa_perbekalan_fpo"
    assert match_category_key("MENERIMA &MENYIMPAN PERBEKALAN FARMASI (FPO)") == "terima_simpan_perbekalan_fpo"
    assert match_category_key("MONITORING SUHU DAN KELEMBABAN") == "monitoring_suhu_kelembaban"
    assert match_category_key("MONITORING SUHU DAN KELEMBAPAN") == "monitoring_suhu_kelembaban"
    assert match_category_key("PENGEMBANGAN KOMPTENSI") == "pengembangan_kompetensi"
    assert match_category_key("SERAH TERIMA KESESUAIAN STOK NARKOTIKA PSIKOTROPIKA") == "serah_terima_stok_narkotika"


def test_detect_template_recovers_group_headers(tmp_path):
    path = tmp_path / "template.docx"
    _build_synthetic_template(path)

    detection = detect_template(path)
    # The group-header row spans every grid column (date + categories).
    assert sum(span for _, span in detection.group_headers) == detection.total_columns


def test_detect_template_finds_activity_table(tmp_path):
    path = tmp_path / "template.docx"
    _build_synthetic_template(path)

    detection = detect_template(path)

    assert detection.table_index == 1  # the wide table, not the decoy
    assert detection.date_column_index == 0
    assert detection.header_row_count == 2
    assert detection.data_row_count == 31
    assert detection.total_row_is_last is True
    assert len(detection.columns) == 6
    assert {column.key for column in detection.columns if column.key} == {
        "resep_individual",
        "unit_dose_dispensing",
        "menerima_menyimpan_perbekalan",
        "cek_stok_narkotika_oot",
        "monitoring_trolly_emergency",
        "monitoring_suhu_kelembaban",
    }


def test_detect_template_missing_file_raises(tmp_path):
    try:
        detect_template(tmp_path / "nope.docx")
        raise AssertionError("expected TemplateImportError")
    except TemplateImportError:
        pass


def test_build_imported_definition_skips_ignored_columns(tmp_path):
    path = tmp_path / "laporan_custom.docx"
    _build_synthetic_template(path)
    detection = detect_template(path)

    selected = [(column.column_index, column.key) for column in detection.columns[:2]]
    selected.append((detection.columns[2].column_index, None))

    definition = build_imported_definition(path, "Laporan Custom", detection, selected)

    assert definition.name == "Laporan Custom"
    assert definition.id.startswith("imported_")
    assert definition.output_prefix.startswith("laporan_custom")
    # The definition references the stored copy inside the app template dir,
    # not the original file.
    assert definition.template_path != path
    assert definition.template_path.parent == template_registry.TEMPLATE_DIR
    assert definition.template_path.read_bytes() == path.read_bytes()
    assert len(definition.categories) == 2
    assert [column.key for column in definition.categories] == [key for _, key in selected if key]


def test_build_imported_definition_accepts_custom_labels(tmp_path):
    path = tmp_path / "laporan_custom.docx"
    _build_synthetic_template(path)
    detection = detect_template(path)

    first = detection.columns[0]
    definition = build_imported_definition(
        path,
        "Dengan Label",
        detection,
        [(first.column_index, first.key, "Resep (Custom)")],
    )

    assert definition.categories[0].label == "Resep (Custom)"
    assert definition.categories[0].key == first.key


def test_registry_persists_and_activates_imported_template(db, tmp_path):
    path = tmp_path / "laporan_custom.docx"
    _build_synthetic_template(path)
    detection = detect_template(path)
    selected = [(column.column_index, column.key) for column in detection.columns]

    registry = TemplateRegistry(AppSettingsRepository())
    definition = build_imported_definition(path, "Laporan Custom", detection, selected)
    registry.save_imported(definition)

    ids = [item.id for item in registry.all()]
    assert ids[:-1] == [template.id for template in BUILTIN_TEMPLATES]
    assert ids[-1] == definition.id
    assert registry.get(definition.id) == definition

    registry.set_active(definition.id)
    assert registry.get_active().id == definition.id

    registry.delete_imported(definition.id)
    assert registry.get(definition.id) is None


def test_registry_active_falls_back_to_builtin(db):
    registry = TemplateRegistry(AppSettingsRepository())
    assert registry.get_active().id == BUILTIN_TEMPLATE.id


def test_registry_ignores_corrupt_imported_data(db):
    settings = AppSettingsRepository()
    settings.set("imported_templates", json.dumps([{"bad": "data"}]))

    registry = TemplateRegistry(settings)
    assert registry.all() == list(BUILTIN_TEMPLATES)
