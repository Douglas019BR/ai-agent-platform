import http.client
import sys

from ai_agent_platform.firestore_emulator import (
    EmulatorHostNotConfiguredError,
    require_emulator_host,
)


def main() -> int:
    try:
        host_port = require_emulator_host()
    except EmulatorHostNotConfiguredError as exc:
        print(f"ERRO: {exc}")
        return 1
    host, _, port = host_port.partition(":")
    try:
        conn = http.client.HTTPConnection(host, int(port), timeout=5)
        conn.request("GET", "/")
        status = conn.getresponse().status
        conn.close()
    except OSError as exc:
        print(f"ERRO: emulador inacessível em {host_port}: {exc}")
        return 1
    if status != 200:
        print(f"ERRO: emulador em {host_port} retornou HTTP {status}")
        return 1
    print(f"OK: Firestore Emulator respondendo em {host_port} (HTTP {status})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
