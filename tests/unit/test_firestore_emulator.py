import pytest

from ai_agent_platform.firestore_emulator import (
    DEFAULT_EMULATOR_PROJECT,
    EMULATOR_HOST_ENV,
    EmulatorHostNotConfiguredError,
    InvalidEmulatorProjectError,
    build_emulator_client,
    require_demo_project,
    require_emulator_host,
    resolve_project_id,
)


def test_require_host_raises_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(EMULATOR_HOST_ENV, raising=False)
    with pytest.raises(EmulatorHostNotConfiguredError):
        require_emulator_host()


def test_require_host_returns_when_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(EMULATOR_HOST_ENV, "127.0.0.1:8080")
    assert require_emulator_host() == "127.0.0.1:8080"


def test_require_demo_project_rejects_real_project() -> None:
    with pytest.raises(InvalidEmulatorProjectError):
        require_demo_project("meu-projeto-real")


def test_resolve_project_id_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    assert resolve_project_id() == DEFAULT_EMULATOR_PROJECT


def test_build_client_requires_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(EMULATOR_HOST_ENV, raising=False)
    with pytest.raises(EmulatorHostNotConfiguredError):
        build_emulator_client()
