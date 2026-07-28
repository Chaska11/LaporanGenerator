from dataclasses import dataclass


@dataclass(slots=True)
class Employee:
    name: str
    nip: str
    rank: str
    group: str
    position: str
