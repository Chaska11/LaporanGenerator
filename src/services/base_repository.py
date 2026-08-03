from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from database import db


class BaseRepository:
    """Generic get_all / replace_all for master-data models.

    Subclasses only declare ``model`` (the ORM class) and ``sort_key`` (the
    column attribute used to order ``get_all`` results).
    """

    model = None
    sort_key = None

    def get_all(self) -> list:
        with db.get_session() as session:
            query = select(self.model)
            if self.sort_key is not None:
                query = query.order_by(getattr(self.model, self.sort_key))
            return list(session.scalars(query))

    def replace_all(self, records: list, session: Session | None = None) -> None:
        """Replace all rows.

        Pass a shared ``session`` to run this together with other operations
        inside one transaction; otherwise a private session is used.
        """
        if session is None:
            with db.get_session() as session:
                self._replace_all(session, records)
                session.commit()
        else:
            self._replace_all(session, records)

    def _replace_all(self, session: Session, records: list) -> None:
        session.execute(delete(self.model))
        session.add_all(records)
