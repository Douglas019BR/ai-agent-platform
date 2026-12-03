import importlib.util
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "secret_scan.py"
_SPEC = importlib.util.spec_from_file_location("secret_scan", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
secret_scan = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(secret_scan)


def test_detects_known_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_key = "AIza" + "1" * 35
    monkeypatch.setattr(secret_scan, "tracked_files", lambda: ["config.py"])
    monkeypatch.setattr(Path, "is_file", lambda self: True)
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda self, **kwargs: f"KEY = '{fake_key}'",
    )
    assert secret_scan.main() == 1


@pytest.mark.parametrize("name", ["README.md", ".env.example", "uv.lock"])
def test_detects_secret_in_previously_excluded_files(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    fake_key = "AIza" + "1" * 35
    monkeypatch.setattr(secret_scan, "tracked_files", lambda: [name])
    monkeypatch.setattr(Path, "is_file", lambda self: True)
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda self, **kwargs: f"KEY = '{fake_key}'",
    )
    assert secret_scan.main() == 1


def test_placeholder_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(secret_scan, "tracked_files", lambda: [".env.example"])
    monkeypatch.setattr(Path, "is_file", lambda self: True)
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda self, **kwargs: "GOOGLE_API_KEY=chave-ficticia",
    )
    assert secret_scan.main() == 0
