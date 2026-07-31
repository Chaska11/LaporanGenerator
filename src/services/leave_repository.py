from sqlalchemy import select

from database import db
from models.leave import Leave


class LeaveRepository:
    def get_all(self) -> list[Leave]:
        with db.get_session() as session:
            return list(session.scalars(select(Leave).order_by(Leave.date)))

    def replace_all(self, leaves: list[Leave]) -> None:
        with db.get_session() as session:
            session.query(Leave).delete()
            session.add_all(leaves)
            session.commit()
