from sqlalchemy import select

from database import db
from models.signer import Signer


class SignerRepository:
    def get_all(self) -> list[Signer]:
        with db.get_session() as session:
            return list(session.scalars(select(Signer).order_by(Signer.name)))

    def replace_all(self, signers: list[Signer]) -> None:
        with db.get_session() as session:
            session.query(Signer).delete()
            session.add_all(signers)
            session.commit()
