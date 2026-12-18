import importlib.util
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_architecture.py"
_SPEC = importlib.util.spec_from_file_location("check_architecture", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
check_architecture = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_architecture)


def test_clean_layers_pass(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    allowed = tmp_path / "service.py"
    allowed.write_text(
        "from ai_agent_platform.domain.protocols import PromptRepository\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_architecture, "ROOT", tmp_path)
    monkeypatch.setattr(check_architecture, "SCAN_DIRS", (tmp_path,))
    assert check_architecture.main() == 0


def test_forbidden_import_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    bad = tmp_path / "bad.py"
    bad.write_text("import fastapi\n", encoding="utf-8")
    monkeypatch.setattr(check_architecture, "ROOT", tmp_path)
    monkeypatch.setattr(check_architecture, "SCAN_DIRS", (tmp_path,))
    assert check_architecture.main() == 1


@pytest.mark.parametrize(
    "source",
    [
        "from ai_agent_platform.providers.gemini import GeminiProvider\n",
        "from ai_agent_platform.providers import gemini\n",
        "import firebase_admin\n",
        "from firebase_admin import credentials\n",
        "from ai_agent_platform.repositories.memory_prompt_repository "
        "import InMemoryPromptRepository\n",
        "from ai_agent_platform.repositories import memory_other\n",
    ],
)
def test_concrete_adapter_import_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, source: str
) -> None:
    bad = tmp_path / "bad.py"
    bad.write_text(source, encoding="utf-8")
    monkeypatch.setattr(check_architecture, "ROOT", tmp_path)
    monkeypatch.setattr(check_architecture, "SCAN_DIRS", (tmp_path,))
    assert check_architecture.main() == 1


def test_protocol_import_via_package_is_allowed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    allowed = tmp_path / "service.py"
    allowed.write_text(
        "from ai_agent_platform.providers import protocols\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_architecture, "ROOT", tmp_path)
    monkeypatch.setattr(check_architecture, "SCAN_DIRS", (tmp_path,))
    assert check_architecture.main() == 0
