from contextlib import contextmanager
from datetime import date
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from database.base import Base
from models.app_setting import AppSetting
from models.employee import Employee
from models.holiday import Holiday
from models.leave import Leave
from models.signer import Signer

DEFAULT_DB_PATH = Path.home() / ".laporan_generator" / "laporan_generator.db"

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


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create the engine/session factory and make sure tables + seed data exist.

    Accepts either a filesystem path or a SQLAlchemy URL string.
    """
    global SessionLocal

    raw = str(db_path)
    if raw == ":memory:":
        database_url = "sqlite:///:memory:"
    elif raw.startswith("sqlite"):
        database_url = raw
    else:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{path}"

    engine = create_engine(database_url)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    Base.metadata.create_all(engine)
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
