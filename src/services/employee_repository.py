from sqlalchemy import select

from database import db
from models.employee import Employee


class EmployeeRepository:
    def get_all(self) -> list[Employee]:
        with db.get_session() as session:
            return list(session.scalars(select(Employee).order_by(Employee.name)))

    def replace_all(self, employees: list[Employee]) -> None:
        with db.get_session() as session:
            session.query(Employee).delete()
            session.add_all(employees)
            session.commit()
