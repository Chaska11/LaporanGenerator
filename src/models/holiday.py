from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class Holiday:
    date: date
    name: str
