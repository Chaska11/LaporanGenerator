from typing import TypedDict


class InputData(TypedDict):
    month: str
    year: int
    document_number: str
    signer: str
    output_folder: str