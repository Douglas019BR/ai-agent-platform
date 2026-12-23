import http.client

import pytest

from ai_agent_platform.firestore_emulator import require_emulator_host


@pytest.mark.integration
def test_emulator_reachable() -> None:
    host, _, port = require_emulator_host().partition(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=5)
    conn.request("GET", "/")
    status = conn.getresponse().status
    conn.close()
    assert status == 200
