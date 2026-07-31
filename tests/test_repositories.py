from datetime import date

from models.employee import Employee
from models.holiday import Holiday
from models.leave import Leave
from models.signer import Signer
from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository


def test_employee_repository_roundtrip(db):
    repo = EmployeeRepository()
    assert len(repo.get_all()) == 1  # seeded

    repo.replace_all(
        [
            Employee(name="A", nip="1", rank="r", group="g", position="p"),
            Employee(name="B", nip="2", rank="r", group="g", position="p"),
        ]
    )
    names = [employee.name for employee in repo.get_all()]
    assert names == ["A", "B"]


def test_signer_repository_roundtrip(db):
    repo = SignerRepository()
    assert len(repo.get_all()) == 1

    repo.replace_all([Signer(name="Dr. X", position="Direktur", rank="Pembina", nip="99")])
    assert repo.get_all()[0].name == "Dr. X"


def test_holiday_repository_roundtrip(db):
    repo = HolidayRepository()
    assert len(repo.get_all()) == 1

    repo.replace_all([Holiday(date=date(2026, 8, 17), name="HUT RI")])
    holiday = repo.get_all()[0]
    assert holiday.date == date(2026, 8, 17)
    assert holiday.name == "HUT RI"


def test_leave_repository_roundtrip(db):
    repo = LeaveRepository()
    assert len(repo.get_all()) == 1

    repo.replace_all([Leave(date=date(2026, 8, 18), leave_type="Sakit")])
    leave = repo.get_all()[0]
    assert leave.date == date(2026, 8, 18)
    assert leave.leave_type == "Sakit"


def test_app_settings_default_folder_roundtrip(db):
    repo = AppSettingsRepository()
    assert repo.get_default_output_folder() == ""

    repo.set_default_output_folder("/tmp/out")
    assert repo.get_default_output_folder() == "/tmp/out"

    repo.set_default_output_folder("/tmp/out2")
    assert repo.get_default_output_folder() == "/tmp/out2"
