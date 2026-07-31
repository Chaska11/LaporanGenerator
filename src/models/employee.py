from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    nip: Mapped[str] = mapped_column(String(50), default="")
    rank: Mapped[str] = mapped_column(String(100), default="")
    group: Mapped[str] = mapped_column(String(20), default="")
    position: Mapped[str] = mapped_column(String(255), default="")
