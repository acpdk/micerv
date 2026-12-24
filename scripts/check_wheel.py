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
    # The lists by language are package data.
    check = "from micerv.language import known_languages, pack; assert pack('es-ES')"
    subprocess.run([*tool[:-1], "python", "-c", check], cwd=folder, check=True)
