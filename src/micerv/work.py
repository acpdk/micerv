"""A work on disk: work.json, its design files and its scenes."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import time
import uuid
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
CLAIM_ATTEMPTS, CLAIM_WAIT_SECONDS = 50, 0.02


def find_root(start: Path) -> Path | None:
    start = start.resolve()
    return next((d for d in (start, *start.parents) if _is_work(d / WORK_FILE)), None)


def _is_work(path: Path) -> bool:
    """Other programs use the name too. A file that cannot be read may be a damaged work."""
    if not path.is_file():
        return False
    try:
        return "kind" in read_object(path)
    except BadInput:
        return True


def read_text(path: Path) -> str:
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise BadInput(f"{path} is not a file.")
        with path.open("rb") as file:
            return decode(file.read(MAX_FILE_BYTES + 1), str(path))
    except OSError as error:
        raise BadInput(f"Cannot read {path}: {error}") from error


def decode(raw: bytes, source: str) -> str:
    if len(raw) > MAX_FILE_BYTES:
        raise BadInput(f"{source} is larger than {MAX_FILE_BYTES} bytes.")
    try:
        return raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError as error:
        raise BadInput(f"{source} is not UTF-8 text: {error}") from error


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


def _make_real_folder(folder: Path) -> None:
    """A link in a downloaded work could send what is written here outside it."""
    for part in (folder.parent, folder):  # .micerv/ and .micerv/readings/
        if part.is_symlink():
            raise BadInput(f"{part} is a link; use a real folder.")
    folder.mkdir(parents=True, exist_ok=True)


def write_bytes(path: Path, content: bytes) -> None:
    """Replace the file in one step, so a cut in the middle keeps the previous version.

    The new file has a random name of its own, and a link at `path` is replaced, not followed.
    """
    _make_real_folder(path.parent)
    temporary = path.with_name(f".{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("xb") as file:
            file.write(content)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def write_object(path: Path, data: dict) -> None:
    """Refuses what read_object would refuse later, before touching the file."""
    try:
        content = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    except (UnicodeEncodeError, RecursionError) as error:
        raise BadInput(f"This cannot be saved as JSON: {error}") from error
    if len(content) > MAX_FILE_BYTES:
        raise BadInput(f"This is larger than {MAX_FILE_BYTES} bytes and was not saved.")
    write_bytes(path, content)


def create_record(folder: Path, prefix: str, data: dict) -> str:
    """Save data under the next free id (r001, r002...) and return the id."""
    used = [int(p.stem[1:]) for p in folder.glob(f"{prefix}*.json") if RECORD_ID.fullmatch(p.stem)]
    number = max(used, default=0) + 1
    while not _save_new(folder, f"{prefix}{number:03d}", data):
        number += 1
    return f"{prefix}{number:03d}"


def _save_new(folder: Path, record_id: str, data: dict) -> bool:
    """False when the id is taken, also by another process that is saving it right now."""
    if not RECORD_ID.fullmatch(record_id):
        raise BadInput(f"There are no ids left in {folder}.")
    _make_real_folder(folder)
    path, claim = folder / f"{record_id}.json", folder / f"{record_id}.claim"
    if not _claim(claim):
        return False
    try:
        if path.exists():
            return False
        write_object(path, {**data, "id": record_id})
        return True
    finally:
        claim.unlink(missing_ok=True)


def _claim(path: Path) -> bool:
    """Create the file, or say that another process has it."""
    for _ in range(CLAIM_ATTEMPTS):
        try:
            path.touch(exist_ok=False)
            return True
        except FileExistsError:
            return False
        except PermissionError as error:
            # Windows answers this while another process is deleting the file.
            refused = error
            time.sleep(CLAIM_WAIT_SECONDS)
    raise refused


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
    visible = [p for p in folder.glob("*.md") if not p.name.startswith(".")]
    links = [p.name for p in (folder, *visible) if p.is_symlink()]
    if links:
        raise BadInput(f"The text must be real files, not links: {', '.join(links)}.")
    files = sorted(visible, key=lambda p: (int(p.stem.split("-")[0])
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
