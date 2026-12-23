import pytest

from ai_agent_platform.firestore_emulator import (
    EMULATOR_HOST_ENV,
    EmulatorHostNotConfiguredError,
    require_emulator_host,
)


def test_require_host_raises_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(EMULATOR_HOST_ENV, raising=False)
    with pytest.raises(EmulatorHostNotConfiguredError):
        require_emulator_host()


def test_require_host_returns_when_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(EMULATOR_HOST_ENV, "127.0.0.1:8080")
    assert require_emulator_host() == "127.0.0.1:8080"
