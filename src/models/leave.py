from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class Leave:
    date: date
    leave_type: str
