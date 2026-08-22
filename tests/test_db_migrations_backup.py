from datetime import date, timedelta

from sqlalchemy import create_engine, text

import database.db as database_module
from database.db import SCHEMA_VERSION, _apply_migrations, _backup_database, init_db


def test_init_db_sets_schema_version(tmp_path):
    init_db(tmp_path / "fresh.db", backup=False)

    engine = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")
    with engine.connect() as connection:
        assert int(connection.execute(text("PRAGMA user_version")).scalar_one()) == SCHEMA_VERSION


def test_migration_applies_to_outdated_database(tmp_path):
    db_file = tmp_path / "old.db"

    # Simulate a v0 database (created before schema versioning existed).
    engine = create_engine(f"sqlite:///{db_file}")
    with engine.connect() as connection:
        connection.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
        connection.execute(text("PRAGMA user_version = 0"))
        connection.commit()
    engine.dispose()

    original_version, original_migrations = database_module.SCHEMA_VERSION, database_module.MIGRATIONS
    database_module.SCHEMA_VERSION = 2
    database_module.MIGRATIONS = {1: ["ALTER TABLE sample ADD COLUMN note TEXT"]}
    try:
        engine = create_engine(f"sqlite:///{db_file}")
        _apply_migrations(engine)
        with engine.connect() as connection:
            columns = [row[1] for row in connection.execute(text("PRAGMA table_info(sample)"))]
            assert "note" in columns
            assert int(connection.execute(text("PRAGMA user_version")).scalar_one()) == 2
    finally:
        database_module.SCHEMA_VERSION = original_version
        database_module.MIGRATIONS = original_migrations


def test_backup_created_once_per_day(monkeypatch, tmp_path):
    backup_dir = tmp_path / "backups"
    monkeypatch.setattr(database_module, "BACKUP_DIR", backup_dir)

    db_file = tmp_path / "laporan_generator.db"
    db_file.write_bytes(b"stub")

    first = _backup_database(db_file)
    assert first is not None and first.exists()
    assert first.parent == backup_dir

    # Same day -> no duplicate backup.
    assert _backup_database(db_file) is None


def test_backup_retention_prunes_old_files(monkeypatch, tmp_path):
    monkeypatch.setattr(database_module, "BACKUP_DIR", tmp_path / "backups")
    monkeypatch.setattr(database_module, "BACKUP_RETENTION", 3)

    backup_dir = tmp_path / "backups"
    backup_dir.mkdir()
    for days in range(1, 7):  # six stale backups
        stamp = (date.today() - timedelta(days=days)).isoformat()
        (backup_dir / f"laporan_generator_{stamp}.db").write_bytes(b"old")

    db_file = tmp_path / "laporan_generator.db"
    db_file.write_bytes(b"stub")

    _backup_database(db_file)

    remaining = sorted(backup_dir.glob("laporan_generator_*.db"))
    assert len(remaining) == 3
    # Only the newest backups survive (today's copy included).
    stamps = {name.removeprefix("laporan_generator_")[:10] for name in (r.name for r in remaining)}
    assert date.today().isoformat() in stamps


def test_backup_skips_missing_database(monkeypatch, tmp_path):
    monkeypatch.setattr(database_module, "DEFAULT_DB_PATH", tmp_path / "laporan_generator.db")
    assert _backup_database(tmp_path / "laporan_generator.db") is None


def test_init_db_on_default_location_backs_up_existing_db(tmp_path, monkeypatch):
    """init_db on the default path triggers a daily backup before schema work."""
    fake_db = tmp_path / "laporan_generator.db"
    engine = create_engine(f"sqlite:///{fake_db}")
    with engine.connect() as connection:
        connection.execute(text("CREATE TABLE legacy (id INTEGER)"))
        connection.commit()
    engine.dispose()

    monkeypatch.setattr(database_module, "DEFAULT_DB_PATH", fake_db)
    monkeypatch.setattr(database_module, "BACKUP_DIR", tmp_path / "backups")

    init_db(fake_db)

    backups = list((tmp_path / "backups").glob("laporan_generator_*.db"))
    assert len(backups) == 1
    # The backup still holds the pre-migration content.
    backup_engine = create_engine(f"sqlite:///{backups[0]}")
    with backup_engine.connect() as connection:
        names = {row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
    assert "legacy" in names
