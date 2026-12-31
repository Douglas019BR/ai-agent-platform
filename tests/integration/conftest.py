import pytest

from ai_agent_platform.firestore_emulator import require_emulator_host


@pytest.fixture(autouse=True)
def require_emulator() -> None:
    require_emulator_host()
