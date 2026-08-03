from models.holiday import Holiday
from services.base_repository import BaseRepository


class HolidayRepository(BaseRepository):
    model = Holiday
    sort_key = "date"
