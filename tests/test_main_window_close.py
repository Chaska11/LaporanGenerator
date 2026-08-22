from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMessageBox

from ui.main_window import MainWindow


def _close_event() -> QCloseEvent:
    return QCloseEvent()


def test_close_event_accepted_when_clean(qapp, db):
    window = MainWindow()
    event = _close_event()
    window.closeEvent(event)
    assert event.isAccepted()


def test_close_event_ignored_when_unsaved_cancelled(qapp, db, monkeypatch):
    window = MainWindow()
    window.settings_page._mark_dirty()
    monkeypatch.setattr(
        "ui.pages.settings_page.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.Cancel,
    )
    event = _close_event()
    window.closeEvent(event)
    assert not event.isAccepted()


def test_close_event_refused_while_generating(qapp, db, monkeypatch):
    window = MainWindow()
    monkeypatch.setattr(window.preview_page, "is_generating", lambda: True)
    shown = []
    monkeypatch.setattr(
        "ui.main_window.QMessageBox.information",
        lambda *args, **kwargs: shown.append(args[1]),
    )
    event = _close_event()
    window.closeEvent(event)
    assert not event.isAccepted()
    assert shown == ["Sedang Memproses"]
