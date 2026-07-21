from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class Shift:
    date: date
    shift_name: str
