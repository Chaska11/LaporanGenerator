from datetime import date

from sqlalchemy import Date, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Leave(Base):
    __tablename__ = "leaves"
    __table_args__ = (UniqueConstraint("date", name="uq_leaves_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date)
    leave_type: Mapped[str] = mapped_column(String(255))
