import http.client
import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "check_emulator",
    Path(__file__).resolve().parents[2] / "scripts" / "check_emulator.py",
)
assert _SPEC is not None and _SPEC.loader is not None
check_emulator = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_emulator)


def test_main_returns_failure_on_http_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8080")

    class FakeResponse:
        status = 503

    class FakeConnection:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def request(self, method: str, path: str) -> None:
            pass

        def getresponse(self) -> FakeResponse:
            return FakeResponse()

        def close(self) -> None:
            pass

    monkeypatch.setattr(http.client, "HTTPConnection", FakeConnection)
    assert check_emulator.main() == 1
    assert "HTTP 503" in capsys.readouterr().out
