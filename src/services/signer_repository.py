from models.signer import Signer
from services.base_repository import BaseRepository


class SignerRepository(BaseRepository):
    model = Signer
    sort_key = "name"
