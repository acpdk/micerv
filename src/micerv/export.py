"""Build the finished text as Markdown and EPUB 3."""

from __future__ import annotations

import re
import uuid
import zipfile
from datetime import UTC, datetime
from html import escape
from pathlib import Path

from micerv.work import STATE_DIR, text_hash, write_object

EXPORT_RECORD = f"{STATE_DIR}/export.json"
SCENE_BREAK = "* * *"
CONTAINER = ('<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" '
             'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile '
             'full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles>'
             "</container>\n")


def slug(title: str) -> str:
    return re.sub(r"[^\w]+", "-", title.casefold()).strip("-_") or "work"


def _inline(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text))
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)


def _page(title: str, language: str, body: str) -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" '
            f'xmlns:epub="http://www.idpf.org/2007/ops" lang="{language}" xml:lang="{language}">'
            f"<head><title>{escape(title)}</title></head><body>{body}</body></html>\n")


def _text_body(title: str, scenes: dict[str, str]) -> str:
    parts = []
    for text in scenes.values():
        blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
        parts.append("".join(f"<p>{_inline(' '.join(b.split()))}</p>" for b in blocks))
    return f"<h1>{escape(title)}</h1>" + "<hr/>".join(parts)


def _package(work: dict, identifier: str) -> str:
    modified = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    author = work.get("author")
    creator = f"<dc:creator>{escape(author)}</dc:creator>" if isinstance(author, str) and author \
        else ""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<package version="3.0" '
            'unique-identifier="id" xmlns="http://www.idpf.org/2007/opf">'
            '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:identifier id="id">urn:uuid:{identifier}</dc:identifier>'
            f"<dc:title>{escape(work['title'])}</dc:title>{creator}"
            f"<dc:language>{work['language']}</dc:language>"
            f'<meta property="dcterms:modified">{modified}</meta></metadata><manifest>'
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
            '<item id="text" href="text.xhtml" media-type="application/xhtml+xml"/></manifest>'
            '<spine><itemref idref="text"/></spine></package>\n')


def build(root: Path, work: dict, scenes: dict[str, str]) -> list[str]:
    """Write build/<title>.md and .epub, and return their paths."""
    folder, name = root / "build", slug(work["title"])
    folder.mkdir(exist_ok=True)
    markdown = f"\n\n{SCENE_BREAK}\n\n".join(t.strip() for t in scenes.values())
    (folder / f"{name}.md").write_text(f"# {work['title']}\n\n{markdown}\n", encoding="utf-8")
    title, language = work["title"], work["language"]
    contents = ('<nav epub:type="toc"><ol><li><a href="text.xhtml">'
                f"{escape(title)}</a></li></ol></nav>")
    with zipfile.ZipFile(folder / f"{name}.epub", "w", zipfile.ZIP_DEFLATED) as book:
        # The EPUB standard wants this entry first and uncompressed.
        book.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        book.writestr("META-INF/container.xml", CONTAINER)
        book.writestr("book.opf", _package(work, str(uuid.uuid4())))
        book.writestr("nav.xhtml", _page(title, language, contents))
        book.writestr("text.xhtml", _page(title, language, _text_body(title, scenes)))
    files = [f"build/{name}.md", f"build/{name}.epub"]
    write_object(root / EXPORT_RECORD, {"format": 1, "text_hash": text_hash(scenes),
                                        "files": files})
    return files
