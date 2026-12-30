import os

import httpx
from google.cloud import firestore

EMULATOR_HOST_ENV = "FIRESTORE_EMULATOR_HOST"
PROJECT_ENV = "GOOGLE_CLOUD_PROJECT"
DEFAULT_EMULATOR_PROJECT = "demo-ai-agent-platform"


class EmulatorHostNotConfiguredError(RuntimeError):
    def __init__(self) -> None:
        super().__init__(
            "FIRESTORE_EMULATOR_HOST não está definido; "
            "recusando contato com o Firestore real. Suba o emulador primeiro."
        )


class InvalidEmulatorProjectError(RuntimeError):
    def __init__(self, project_id: str) -> None:
        super().__init__(
            f"Projeto '{project_id}' não é fictício (prefixo demo-); "
            "recusando contato com o Firestore real."
        )


def require_emulator_host() -> str:
    host = os.environ.get(EMULATOR_HOST_ENV)
    if not host:
        raise EmulatorHostNotConfiguredError()
    return host


def require_demo_project(project_id: str) -> str:
    if not project_id.startswith("demo-"):
        raise InvalidEmulatorProjectError(project_id)
    return project_id


def resolve_project_id(project_id: str | None = None) -> str:
    chosen = project_id or os.environ.get(PROJECT_ENV) or DEFAULT_EMULATOR_PROJECT
    return require_demo_project(chosen)


def build_emulator_client(
    project_id: str | None = None, host: str | None = None
) -> firestore.Client:
    resolved_host = host or require_emulator_host()
    os.environ[EMULATOR_HOST_ENV] = resolved_host
    return firestore.Client(project=resolve_project_id(project_id))


def clear_firestore(project_id: str, host: str) -> None:
    host_only, _, port = host.partition(":")
    project = require_demo_project(project_id)
    url = (
        f"http://{host_only}:{port}/emulator/v1/projects/{project}"
        "/databases/(default)/documents"
    )
    response = httpx.delete(url, timeout=5)
    response.raise_for_status()
