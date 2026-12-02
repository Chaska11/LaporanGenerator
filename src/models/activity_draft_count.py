from datetime import date

from sqlalchemy import Date, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class ActivityDraftCount(Base):
    __tablename__ = "activity_draft_counts"
    __table_args__ = (
        UniqueConstraint("date", "template_id", "category_key", name="uq_activity_draft_counts"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    template_id: Mapped[str] = mapped_column(String(100), index=True)
    category_key: Mapped[str] = mapped_column(String(100))
    count: Mapped[int] = mapped_column(Integer, default=0)
