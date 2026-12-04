import pytest

from ai_agent_platform import demo_offline


def test_demo_offline_prints_all_cases(capsys: pytest.CaptureFixture[str]) -> None:
    demo_offline.main()
    output = capsys.readouterr().out
    for marker in [
        "DEMO OFFLINE",
        "POST /chat",
        "POST /extract ticket",
        "POST /extract campos",
        "POST /classify",
        "Erro 429",
        "Erro 502",
    ]:
        assert marker in output
    assert "GOOGLE_API_KEY" not in output
