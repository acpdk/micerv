"""A work on disk: work.json, its design files and its scenes."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from micerv.envelope import BadInput

WORK_FILE = "work.json"
SOUL_FILE = "docs/soul.json"
OUTLINE_FILE = "docs/outline.json"
TEXT_DIR = "text"
STATE_DIR = ".micerv"
SCENE_ID = re.compile(r"[0-9]{2,3}-[a-z0-9]+(?:-[a-z0-9]+)*")
RECORD_ID = re.compile(r"[a-z][0-9]{3,6}")
MAX_FILE_BYTES = 5_000_000


def find_root(start: Path) -> Path | None:
    start = start.resolve()
    return next((d for d in (start, *start.parents) if (d / WORK_FILE).is_file()), None)


def read_text(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            raise BadInput(f"{path} is larger than {MAX_FILE_BYTES} bytes.")
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise BadInput(f"Cannot read {path}: {error}") from error


def parse_object(text: str, source: str) -> dict:
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise BadInput(f"{source} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise BadInput(f"{source} must hold one JSON object.")
    return data


def read_object(path: Path) -> dict:
    return parse_object(read_text(path), str(path))


def write_object(path: Path, data: dict) -> None:
    """Replace the file in one step, so a cut in the middle keeps the previous version."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def create_record(folder: Path, prefix: str, data: dict) -> str:
    """Save data under the next free id (r001, r002...) and return the id."""
    used = [int(p.stem[1:]) for p in folder.glob(f"{prefix}*.json") if RECORD_ID.fullmatch(p.stem)]
    record_id = f"{prefix}{max(used, default=0) + 1:03d}"
    write_object(folder / f"{record_id}.json", {"id": record_id, **data})
    return record_id


def record_path(folder: Path, record_id: str) -> Path:
    path = folder / f"{record_id}.json"
    if not RECORD_ID.fullmatch(record_id) or not path.is_file():
        raise BadInput(f"There is no record {record_id!r} in {folder}.")
    return path


def records(folder: Path) -> list[dict]:
    return [read_object(p) for p in sorted(folder.glob("*.json")) if RECORD_ID.fullmatch(p.stem)]


def read_scenes(folder: Path) -> dict[str, str]:
    """Scene id -> text, in reading order."""
    if not folder.is_dir():
        return {}
    files = sorted(folder.glob("*.md"), key=lambda p: (int(p.stem.split("-")[0])
                   if SCENE_ID.fullmatch(p.stem) else -1, p.stem))
    wrong = [p.name for p in files if not SCENE_ID.fullmatch(p.stem)]
    if wrong:
        raise BadInput(f"Scene files are named like 01-the-key.md; rename {', '.join(wrong)}.")
    return {p.stem: read_text(p) for p in files}


def text_hash(scenes: dict[str, str]) -> str:
    packed = json.dumps(list(scenes.items()), ensure_ascii=False)
    return hashlib.sha256(packed.encode("utf-8", "surrogatepass")).hexdigest()[:16]


def count_words(text: str) -> int:
    return len(re.findall(r"\w+(?:['’-]\w+)*", text))
