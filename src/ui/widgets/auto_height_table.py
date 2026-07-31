from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QAbstractScrollArea, QHeaderView, QTableWidget


class AutoHeightTable(QTableWidget):
    """QTableWidget that grows to fit its rows instead of scrolling
    internally, so the surrounding page scrolls as one unit."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSizeAdjustPolicy(QAbstractScrollArea.AdjustToContents)

    def update_height(self) -> None:
        height = self.horizontalHeader().height()
        height += sum(self.rowHeight(row) for row in range(self.rowCount()))
        height += self.frameWidth() * 2
        if self.horizontalScrollBar().isVisible():
            height += self.horizontalScrollBar().height()
        self.setMinimumHeight(height)
        self.setMaximumHeight(height)

    def insertRow(self, row: int) -> None:
        super().insertRow(row)
        self.update_height()

    def removeRow(self, row: int) -> None:
        super().removeRow(row)
        self.update_height()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.update_height()
