from dataclasses import dataclass


@dataclass(slots=True)
class Signer:
    name: str
    position: str
    rank: str
    nip: str
