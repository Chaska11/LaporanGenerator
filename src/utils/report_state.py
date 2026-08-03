from models.activity_record import ActivityRecord
from models.input_data import InputData


class ReportState:
    """Shared, current report data used by InputPage (writer) and
    PreviewPage (reader) so the pages don't reference each other directly."""

    def __init__(self) -> None:
        self.input_data: InputData | None = None
        self.activity_records: list[ActivityRecord] = []
