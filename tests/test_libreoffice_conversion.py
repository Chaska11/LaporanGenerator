import subprocess
import sys
from pathlib import Path

from services.document_generator import DocumentGenerator


class _StubSettings:
    def __init__(self, libreoffice_path: str = "") -> None:
        self._path = libreoffice_path

    def get_libreoffice_path(self) -> str:
        return self._path


def _candidates_for(generator: DocumentGenerator, tmp_path: Path, monkeypatch) -> list[str]:
    attempted: list[str] = []

    def fake_run(command, **_kwargs):
        attempted.append(command[0])
        raise FileNotFoundError

    monkeypatch.setattr(subprocess, "run", fake_run)
    generator._convert_with_libreoffice(tmp_path / "doc.docx", tmp_path / "doc.pdf")
    return attempted


def test_libreoffice_candidates_include_windows_x86(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr("os.name", "nt")

    candidates = _candidates_for(DocumentGenerator(), tmp_path, monkeypatch)

    assert r"C:\Program Files\LibreOffice\program\soffice.exe" in candidates
    assert r"C:\Program Files (x86)\LibreOffice\program\soffice.exe" in candidates


def test_configured_override_takes_priority(monkeypatch, tmp_path):
    override = "/custom/soffice"
    generator = DocumentGenerator(_StubSettings(override))

    candidates = _candidates_for(generator, tmp_path, monkeypatch)

    assert candidates[0] == override


def test_no_settings_repository_still_works(monkeypatch, tmp_path):
    candidates = _candidates_for(DocumentGenerator(), tmp_path, monkeypatch)
    assert "soffice" in candidates


def test_blank_override_is_ignored(monkeypatch, tmp_path):
    generator = DocumentGenerator(_StubSettings("   "))

    candidates = _candidates_for(generator, tmp_path, monkeypatch)

    assert "soffice" in candidates[0]
