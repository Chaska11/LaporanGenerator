from typing import TypedDict

from models.holiday import Holiday
from models.leave import Leave
from models.shift import Shift


class InputData(TypedDict):
    month: str
    year: int
    document_number: str
    output_folder: str
    holidays: list[Holiday]
    leaves: list[Leave]
    shifts: list[Shift]

    # Signer (pejabat yang menandatangani surat) -> nama_penandatangan, dst.
    signer_name: str
    signer_position: str
    signer_rank: str
    signer_nip: str

    # Pegawai yang direkap aktivitasnya -> nama_pegawai, dst.
    employee_name: str
    employee_nip: str
    employee_rank: str
    employee_group: str
    employee_position: str

    # Info tambahan surat
    quarter: int
    signing_date: str
