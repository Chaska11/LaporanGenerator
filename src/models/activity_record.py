from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class ActivityRecord:
    date: date
    day: int
    day_name: str
    activity: str = ""
    notes: str = ""