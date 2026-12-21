import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = (
    ROOT / "src/ai_agent_platform/domain",
    ROOT / "src/ai_agent_platform/services",
    ROOT / "src/ai_agent_platform/tasks",
)
FORBIDDEN_PREFIXES = (
    "fastapi",
    "google",
    "firebase_admin",
    "ai_agent_platform.providers.gemini",
    "ai_agent_platform.repositories.memory_",
)


def _matches(name: str, prefix: str) -> bool:
    if prefix.endswith("_"):
        return name.startswith(prefix)
    return name == prefix or name.startswith(f"{prefix}.")


def violations() -> list[str]:
    found: list[str] = []
    for directory in SCAN_DIRS:
        for path in sorted(directory.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    names = [
                        f"{module}.{alias.name}" if module else alias.name
                        for alias in node.names
                    ]
                else:
                    continue
                for name in names:
                    if any(_matches(name, prefix) for prefix in FORBIDDEN_PREFIXES):
                        found.append(f"{path.relative_to(ROOT)}:{node.lineno}: {name}")
    return found


def main() -> int:
    found = violations()
    if found:
        print("Architecture check failed:")
        for item in found:
            print(f"  {item}")
        return 1
    print("Architecture check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
