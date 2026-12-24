"""The checks of CI, here: `uv run python scripts/ci.py fast|full`.

fast: lint, repository checks and tests, with no network.
full: fast, the package built and run outside the checkout, and the dependency audit.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAST = (["ruff", "check", "."], [sys.executable, "scripts/check_repo.py"],
        [sys.executable, "-m", "pytest", "-q"])


def full(folder: str) -> tuple[list[str], ...]:
    requirements = str(Path(folder) / "requirements.txt")
    return (["uv", "build", "--wheel", "--out-dir", folder],
            [sys.executable, "scripts/check_wheel.py", folder],
            ["uv", "export", "--frozen", "--no-emit-project", "--quiet", "--output-file",
             requirements],
            ["pip-audit", "--requirement", requirements, "--disable-pip", "--require-hashes",
             "--progress-spinner", "off"])


def run(commands: tuple[list[str], ...]) -> int:
    for command in commands:
        print("==", *command, flush=True)
        code = subprocess.run(command, cwd=ROOT, check=False).returncode
        if code:
            print(f"== failed with exit {code}", flush=True)
            return code
    return 0


def main(arguments: list[str]) -> int:
    if arguments == ["fast"]:
        return run(FAST)
    if arguments == ["full"]:
        with tempfile.TemporaryDirectory() as folder:
            return run(FAST) or run(full(folder))
    print("usage: ci.py fast|full", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
