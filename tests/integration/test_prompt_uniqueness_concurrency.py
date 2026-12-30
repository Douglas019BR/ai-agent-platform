from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from ai_agent_platform.domain.errors import DuplicatePromptNameError
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.firestore_emulator import (
    DEFAULT_EMULATOR_PROJECT,
    build_emulator_client,
    clear_firestore,
    require_emulator_host,
)
from ai_agent_platform.repositories.firestore_prompt_repository import (
    FirestorePromptRepository,
)


@pytest.mark.integration
def test_concurrent_create_same_name_has_single_winner() -> None:
    host = require_emulator_host()
    clear_firestore(DEFAULT_EMULATOR_PROJECT, host)
    repository = FirestorePromptRepository(
        build_emulator_client(DEFAULT_EMULATOR_PROJECT)
    )
    prompts = [
        Prompt(id=uuid4(), name="resumo", content="conteúdo sintético")
        for _ in range(8)
    ]

    def save(prompt: Prompt) -> bool:
        try:
            repository.save(prompt)
            return True
        except DuplicatePromptNameError:
            return False

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(save, prompts))

    assert results.count(True) == 1
    assert results.count(False) == 7
    assert len(repository.list()) == 1
