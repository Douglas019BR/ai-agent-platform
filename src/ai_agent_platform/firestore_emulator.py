import os

EMULATOR_HOST_ENV = "FIRESTORE_EMULATOR_HOST"


class EmulatorHostNotConfiguredError(RuntimeError):
    def __init__(self) -> None:
        super().__init__(
            "FIRESTORE_EMULATOR_HOST não está definido; "
            "recusando contato com o Firestore real. Suba o emulador primeiro."
        )


def require_emulator_host() -> str:
    host = os.environ.get(EMULATOR_HOST_ENV)
    if not host:
        raise EmulatorHostNotConfiguredError()
    return host
