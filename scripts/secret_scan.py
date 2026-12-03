import re
import subprocess
import sys
from pathlib import Path

PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z_-]{35,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)
SKIP_SUFFIXES = frozenset({".md", ".lock"})
SKIP_NAMES = frozenset({".env.example"})


def tracked_files() -> list[str]:
    result = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)
    return [name.decode() for name in result.stdout.split(b"\0") if name]


def main() -> int:
    findings: list[str] = []
    for name in tracked_files():
        path = Path(name)
        if path.suffix in SKIP_SUFFIXES or path.name in SKIP_NAMES:
            continue
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in PATTERNS:
            if pattern.search(text):
                findings.append(f"{name}: {pattern.pattern}")
    if findings:
        print("Secret scan failed:")
        for finding in findings:
            print(f"  {finding}")
        return 1
    print("Secret scan passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
