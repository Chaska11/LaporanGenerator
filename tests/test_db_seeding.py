from database.db import DATABASE_SEEDED_KEY, _seed_if_empty
from models.employee import Employee
from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository


def test_seed_runs_on_fresh_database(db):
    assert len(EmployeeRepository().get_all()) == 1
    assert len(SignerRepository().get_all()) == 1
    assert len(HolidayRepository().get_all()) == 1
    assert len(LeaveRepository().get_all()) == 1


def test_seed_does_not_resurrect_deleted_data(db):
    EmployeeRepository().replace_all([])
    SignerRepository().replace_all([])
    HolidayRepository().replace_all([])
    LeaveRepository().replace_all([])

    _seed_if_empty()

    assert EmployeeRepository().get_all() == []
    assert SignerRepository().get_all() == []
    assert HolidayRepository().get_all() == []
    assert LeaveRepository().get_all() == []


def test_existing_database_without_flag_is_not_overwritten(db):
    custom = Employee(name="Custom", nip="1", rank="r", group="g", position="p")
    EmployeeRepository().replace_all([custom])

    # Simulate a database created before the sentinel existed.
    AppSettingsRepository().set(DATABASE_SEEDED_KEY, "")

    _seed_if_empty()

    assert [employee.name for employee in EmployeeRepository().get_all()] == ["Custom"]
    assert AppSettingsRepository().get(DATABASE_SEEDED_KEY) == "1"
