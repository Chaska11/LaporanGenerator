from datetime import date

from sqlalchemy import select

from database import db
from models.activity_draft_count import ActivityDraftCount


class ActivityDraftRepository:
    """Auto-saved daily activity counts, scoped by template and date.

    A count of zero is not stored (the row is deleted) so loading a period
    only ever returns values the user actually entered.
    """

    def get_counts(
        self,
        start_date: date,
        end_date: date,
        template_id: str,
    ) -> dict[tuple[date, str], int]:
        with db.get_session() as session:
            rows = session.scalars(
                select(ActivityDraftCount).where(
                    ActivityDraftCount.date >= start_date,
                    ActivityDraftCount.date <= end_date,
                    ActivityDraftCount.template_id == template_id,
                )
            ).all()
            return {(row.date, row.category_key): row.count for row in rows}

    def set_count(
        self,
        entry_date: date,
        template_id: str,
        category_key: str,
        value: int,
    ) -> None:
        with db.get_session() as session:
            row = session.scalar(
                select(ActivityDraftCount).where(
                    ActivityDraftCount.date == entry_date,
                    ActivityDraftCount.template_id == template_id,
                    ActivityDraftCount.category_key == category_key,
                )
            )
            if value:
                if row is None:
                    session.add(
                        ActivityDraftCount(
                            date=entry_date,
                            template_id=template_id,
                            category_key=category_key,
                            count=value,
                        )
                    )
                else:
                    row.count = value
            elif row is not None:
                session.delete(row)
            session.commit()
