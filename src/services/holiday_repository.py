from sqlalchemy import select

from database import db
from models.holiday import Holiday


class HolidayRepository:
    def get_all(self) -> list[Holiday]:
        with db.get_session() as session:
            return list(session.scalars(select(Holiday).order_by(Holiday.date)))

    def replace_all(self, holidays: list[Holiday]) -> None:
        with db.get_session() as session:
            session.query(Holiday).delete()
            session.add_all(holidays)
            session.commit()
