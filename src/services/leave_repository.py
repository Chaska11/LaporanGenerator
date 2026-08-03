from models.leave import Leave
from services.base_repository import BaseRepository


class LeaveRepository(BaseRepository):
    model = Leave
    sort_key = "date"
