"""Build the finished text as Markdown and EPUB 3."""

from __future__ import annotations

import hashlib
import io
import json
import re
import uuid
import zipfile
from datetime import UTC, datetime
from html import escape
from pathlib import Path

from micerv.envelope import BadInput
from micerv.language import is_right_to_left
from micerv.work import STATE_DIR, read_object, write_bytes, write_object

EXPORT_RECORD = f"{STATE_DIR}/export.json"
BUILD_DIR = "build"
SCENE_BREAK = "* * *"
MAX_NAME_CHARS = 60
WINDOWS_DEVICE = re.compile(r"con|prn|aux|nul|com[0-9]|lpt[0-9]")
NOT_XML = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
BREAK_LINE = re.compile(r"(?:\*\s*){3,}|(?:-\s*){3,}")
# A dialogue dash starts a paragraph even without a blank line before it.
PARAGRAPH_END = re.compile(r"\n\s*\n|\n(?=[ \t]*—)")
CONTAINER = ('<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" '
             'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile '
             'full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles>'
             "</container>\n")


def slug(title: str) -> str:
    name = re.sub(r"[^\w]+", "-", title.casefold())[:MAX_NAME_CHARS].strip("-_") or "work"
    return f"{name}-text" if WINDOWS_DEVICE.fullmatch(name) else name


def escaped(text: str) -> str:
    return escape(NOT_XML.sub("", text))


def inline(text: str) -> str:
    """Emphasis in Markdown. No span may cross another, or the page is not valid XML."""
    text = re.sub(r"\*{3}(?!\s)([^*]+)(?<!\s)\*{3}", r"<strong><em>\1</em></strong>", escaped(text))
    text = re.sub(r"\*\*(?!\s)((?:[^*]|\*[^*]+\*)+?)(?<!\s)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"\*(?!\s)((?:[^*<]|<strong>[^*<]*</strong>)+)(?<!\s)\*", r"<em>\1</em>", text)


def _page(title: str, language: str, direction: str, body: str) -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" '
            f'xmlns:epub="http://www.idpf.org/2007/ops" lang="{language}" xml:lang="{language}" '
            f'dir="{direction}">'
            f"<head><title>{escaped(title)}</title></head><body>{body}</body></html>\n")


def _block(text: str) -> str:
    return "<hr/>" if BREAK_LINE.fullmatch(text) else f"<p>{inline(' '.join(text.split()))}</p>"


def _text_body(title: str, scenes: dict[str, str]) -> str:
    parts = ["".join(_block(b.strip()) for b in PARAGRAPH_END.split(text) if b.strip())
             for text in scenes.values()]
    return f"<h1>{escaped(title)}</h1>" + "<hr/>".join(parts)


def _package(work: dict, direction: str) -> str:
    modified = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    author = work.get("author")
    creator = f"<dc:creator>{escaped(author)}</dc:creator>" \
        if isinstance(author, str) and author.strip() else ""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<package version="3.0" '
            'unique-identifier="id" xmlns="http://www.idpf.org/2007/opf">'
            '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:identifier id="id">urn:uuid:{uuid.uuid4()}</dc:identifier>'
            f"<dc:title>{escaped(work['title'])}</dc:title>{creator}"
            f"<dc:language>{work['language']}</dc:language>"
            f'<meta property="dcterms:modified">{modified}</meta></metadata><manifest>'
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
            '<item id="text" href="text.xhtml" media-type="application/xhtml+xml"/></manifest>'
            f'<spine page-progression-direction="{direction}"><itemref idref="text"/>'
            "</spine></package>\n")


def _epub(work: dict, scenes: dict[str, str]) -> bytes:
    title, language = work["title"], work["language"]
    direction = "rtl" if is_right_to_left(language, "".join(scenes.values())) else "ltr"
    contents = ('<nav epub:type="toc"><ol><li><a href="text.xhtml">'
                f"{escaped(title)}</a></li></ol></nav>")
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as book:
        # The EPUB standard wants this entry first and uncompressed.
        book.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        book.writestr("META-INF/container.xml", CONTAINER)
        book.writestr("book.opf", _package(work, direction))
        book.writestr("nav.xhtml", _page(title, language, direction, contents))
        book.writestr("text.xhtml", _page(title, language, direction,
                                             _text_body(title, scenes)))
    return file.getvalue()


def content_hash(work: dict, scenes: dict[str, str]) -> str:
    """Of everything that a reader sees in the exported files."""
    seen = [work.get("title"), work.get("author"), work.get("language"), list(scenes.items())]
    return digest(json.dumps(seen).encode())


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def build(root: Path, work: dict, scenes: dict[str, str]) -> list[str]:
    """Write build/<title>.md and .epub, and return their paths."""
    name = f"{BUILD_DIR}/{slug(work['title'])}"
    markdown = f"\n\n{SCENE_BREAK}\n\n".join(t.strip() for t in scenes.values())
    return write_files(root, content_hash(work, scenes), {
        f"{name}.md": f"# {work['title']}\n\n{markdown}\n".encode(),
        f"{name}.epub": _epub(work, scenes)})


def write_files(root: Path, content: str, files: dict[str, bytes]) -> list[str]:
    """Replace what an earlier export wrote, never what the person changed since."""
    record = root / EXPORT_RECORD
    exported = read_object(record)["files"] if record.is_file() else {}
    for file, data in files.items():
        path = root / file
        if path.is_file() and digest(path.read_bytes()) not in (exported.get(file), digest(data)):
            raise BadInput(f"{file} was changed after it was exported. Rename it to keep it, or "
                           "delete it, and export again.")
    for file, data in files.items():
        write_bytes(root / file, data)
    write_object(record, {"format": 1, "content": content,
                          "files": {f: digest(d) for f, d in files.items()}})
    return list(files)
