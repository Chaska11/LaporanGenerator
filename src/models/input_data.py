from typing import TypedDict

from models.holiday import Holiday
from models.leave import Leave
from models.shift import Shift


class InputData(TypedDict):
    month: str
    year: int
    document_number: str
    signer: str
    output_folder: str
    holidays: list[Holiday]
    leaves: list[Leave]
    shifts: list[Shift]