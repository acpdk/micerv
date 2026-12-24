"""Run the built wheel from an empty folder, so a file missing from the package fails here."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

[wheel] = Path(sys.argv[1]).glob("*.whl")
tool = ["uv", "run", "--isolated", "--no-project", "--with", str(wheel), "micerv"]
with tempfile.TemporaryDirectory() as folder:
    subprocess.run([*tool, "init"], cwd=folder, check=True)
    # Reads the cliché list, which is package data.
    scene = Path(folder) / "text/01-one.md"
    scene.parent.mkdir()
    scene.write_text("Nada.", encoding="utf-8")
    subprocess.run([*tool, "check", "prose"], cwd=folder, check=True)
