from contextlib import contextmanager
from datetime import date
from pathlib import Path
import shutil

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from database.base import Base
from models.activity_draft_count import ActivityDraftCount  # noqa: F401 - registers table
from models.employee import Employee
from models.holiday import Holiday
from models.leave import Leave
from models.signer import Signer
from utils.app_paths import BACKUP_DIR, DEFAULT_DB_PATH

__all__ = ["DEFAULT_DB_PATH", "init_db", "get_session", "transaction"]

CURRENT_YEAR = date.today().year

# Seed data as plain tuples; fresh model instances are created per database so
# ORM identity keys from one database are never reused on another.
SEED_EMPLOYEES = [
    ("Siti Aminah, S.Farm., Apt.", "198505052010012001", "Penata Muda", "III/a", "Apoteker Ahli Pertama"),
]
SEED_SIGNERS = [
    ("dr. Budi Santoso, M.Kes", "Kepala Instalasi Farmasi", "Pembina Tk. I", "197001011999031001"),
]
SEED_HOLIDAYS = [
    (date(CURRENT_YEAR, 1, 1), "Libur Nasional"),
]
SEED_LEAVES = [
    (date(CURRENT_YEAR, 1, 5), "Cuti"),
]

# Once set, seed data is never re-inserted (even if the user clears the data
# later), so the app never fights the user's own deletions.
DATABASE_SEEDED_KEY = "database_seeded"

SessionLocal: sessionmaker[Session] | None = None

# ---------------------------------------------------------------------------
# Schema migrations
#
# create_all() creates missing tables but NEVER alters existing ones, so any
# model change on an already-installed database must go through a migration
# below. How to add one:
#   1. Bump SCHEMA_VERSION.
#   2. Add an entry MIGRATIONS[old_version] = [list of ALTER/UPDATE statements]
#      that upgrades a database from `old_version` to `old_version + 1`.
# The current version is stored in the SQLite PRAGMA user_version.
# ---------------------------------------------------------------------------
SCHEMA_VERSION = 1

MIGRATIONS: dict[int, list[str]] = {}

BACKUP_RETENTION = 14


def _apply_migrations(engine) -> None:
    with engine.connect() as connection:
        version = int(connection.execute(text("PRAGMA user_version")).scalar_one())
        while version < SCHEMA_VERSION:
            for statement in MIGRATIONS.get(version, []):
                connection.execute(text(statement))
            version += 1
            # PRAGMA values cannot be bound parameters; safe (internal int).
            connection.execute(text(f"PRAGMA user_version = {version}"))
        connection.commit()


def _backup_database(db_path: Path) -> Path | None:
    """Copy the database into BACKUP_DIR once per day; keep the newest N.

    Cheap insurance for a single-file local SQLite store: master data
    survives corruption or a botched migration. Returns the backup path,
    or None when no copy was needed/possible.
    """
    if not db_path.exists():
        return None

    stamp = date.today().isoformat()
    target = BACKUP_DIR / f"{db_path.stem}_{stamp}{db_path.suffix}"
    if target.exists():
        return None

    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(db_path, target)
    except OSError:
        return None

    backups = sorted(BACKUP_DIR.glob(f"{db_path.stem}_*{db_path.suffix}"))
    for stale in backups[:-BACKUP_RETENTION]:
        try:
            stale.unlink()
        except OSError:
            pass
    return target


def init_db(db_path: str | Path = DEFAULT_DB_PATH, backup: bool = True) -> None:
    """Create the engine/session factory and make sure tables + seed data exist.

    Accepts either a filesystem path or a SQLAlchemy URL string. File-based
    databases are backed up once per day before any schema work happens.
    """
    global SessionLocal

    raw = str(db_path)
    is_memory = raw == ":memory:" or raw == "sqlite:///:memory:"
    if is_memory:
        database_url = "sqlite:///:memory:"
        file_path: Path | None = None
    elif raw.startswith("sqlite"):
        database_url = raw
        file_path = None
    else:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{path}"
        file_path = path

    if backup and file_path == DEFAULT_DB_PATH:
        _backup_database(file_path)

    engine = create_engine(database_url)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    Base.metadata.create_all(engine)
    _apply_migrations(engine)
    _seed_if_empty()


def _seed_if_empty() -> None:
    """Seed demo master data only on the very first launch.

    Uses a sentinel AppSetting so the seed never runs again, even after the
    user deletes all data. Pre-existing databases (created before this sentinel
    existed) are left untouched, not reseeded.
    """
    from services.app_settings_repository import AppSettingsRepository
    from services.employee_repository import EmployeeRepository
    from services.holiday_repository import HolidayRepository
    from services.leave_repository import LeaveRepository
    from services.signer_repository import SignerRepository

    settings = AppSettingsRepository()
    if settings.get(DATABASE_SEEDED_KEY):
        return

    has_data = bool(
        EmployeeRepository().get_all()
        or SignerRepository().get_all()
        or HolidayRepository().get_all()
        or LeaveRepository().get_all()
    )

    if not has_data:
        EmployeeRepository().replace_all(
            [Employee(name=name, nip=nip, rank=rank, group=group, position=position) for name, nip, rank, group, position in SEED_EMPLOYEES]
        )
        SignerRepository().replace_all(
            [Signer(name=name, position=position, rank=rank, nip=nip) for name, position, rank, nip in SEED_SIGNERS]
        )
        HolidayRepository().replace_all([Holiday(date=holiday_date, name=name) for holiday_date, name in SEED_HOLIDAYS])
        LeaveRepository().replace_all([Leave(date=leave_date, leave_type=leave_type) for leave_date, leave_type in SEED_LEAVES])

    settings.set(DATABASE_SEEDED_KEY, "1")


@contextmanager
def transaction():
    """Yield a session that commits on success and rolls back on error.

    Use it to run several repository operations atomically, e.g.::

        with transaction() as session:
            repo_a.replace_all(rows, session)
            repo_b.replace_all(rows, session)
    """
    with get_session() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


def get_session() -> Session:
    if SessionLocal is None:
        raise RuntimeError("init_db() belum dipanggil.")
    return SessionLocal()
