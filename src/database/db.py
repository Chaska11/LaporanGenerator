from datetime import date
from pathlib import Path

from sqlalchemy import Engine, create_engine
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

engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create the engine/session factory and make sure tables + seed data exist.

    Accepts either a filesystem path or a SQLAlchemy URL string.
    """
    global engine, SessionLocal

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
    from services.employee_repository import EmployeeRepository
    from services.holiday_repository import HolidayRepository
    from services.leave_repository import LeaveRepository
    from services.signer_repository import SignerRepository

    if not EmployeeRepository().get_all():
        EmployeeRepository().replace_all(
            [Employee(name=name, nip=nip, rank=rank, group=group, position=position) for name, nip, rank, group, position in SEED_EMPLOYEES]
        )
    if not SignerRepository().get_all():
        SignerRepository().replace_all(
            [Signer(name=name, position=position, rank=rank, nip=nip) for name, position, rank, nip in SEED_SIGNERS]
        )
    if not HolidayRepository().get_all():
        HolidayRepository().replace_all([Holiday(date=holiday_date, name=name) for holiday_date, name in SEED_HOLIDAYS])
    if not LeaveRepository().get_all():
        LeaveRepository().replace_all([Leave(date=leave_date, leave_type=leave_type) for leave_date, leave_type in SEED_LEAVES])


def get_session() -> Session:
    if SessionLocal is None:
        raise RuntimeError("init_db() belum dipanggil.")
    return SessionLocal()
