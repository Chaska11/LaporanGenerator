from models.employee import Employee
from services.base_repository import BaseRepository


class EmployeeRepository(BaseRepository):
    model = Employee
    sort_key = "name"
