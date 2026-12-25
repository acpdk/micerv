"""Download a page or a PDF and keep its words. The only part of MiCerv that opens a connection."""

from __future__ import annotations

import ipaddress
import re
import shutil
import socket
import subprocess
from html.parser import HTMLParser
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from micerv.envelope import BadInput

TIMEOUT_SECONDS = 30
PDF_SECONDS = 60
MAX_DOWNLOAD_BYTES = 20_000_000
MIN_PAGE_CHARS = 200  # less is a cookie wall or a page that a script fills in
HIDDEN_TAGS = frozenset(("script", "style", "noscript", "template", "svg", "nav", "footer"))
INLINE_TAGS = frozenset(("a", "abbr", "b", "bdi", "cite", "code", "em", "i", "mark", "q", "s",
                         "small", "span", "strong", "sub", "sup", "time", "u", "wbr"))
CELL_TAGS = frozenset(("td", "th"))
CHARSET = re.compile(rb"<meta[^>]{0,200}?charset=[\"']?([\w-]{1,40})", re.IGNORECASE)
BY_HAND = "Save its text in a file and use `micerv source add FILE --url URL --title TITLE`."


class _Words(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title, self.parts = "", []
        self._hidden, self._in_title = [], False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in HIDDEN_TAGS:
            self._hidden.append(tag)
        elif tag == "title":
            self._in_title = True
        elif tag not in INLINE_TAGS:
            self.parts.append(" " if tag in CELL_TAGS else "\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._hidden:
            # A tag left open inside this one ends with it.
            del self._hidden[len(self._hidden) - 1 - self._hidden[::-1].index(tag):]
        elif tag == "title":
            self._in_title = False
        elif tag not in INLINE_TAGS:
            self.parts.append(" " if tag in CELL_TAGS else "\n")

    def handle_data(self, data: str) -> None:
        if self._in_title and not self._hidden:
            self.title += data
        elif not self._hidden:
            self.parts.append(data)


def words_of_html(source: str) -> tuple[str, str]:
    """The title and the text a reader sees, one block on each line."""
    parser = _Words()
    parser.feed(source)
    parser.close()
    lines = (" ".join(line.split()) for line in "".join(parser.parts).split("\n"))
    return " ".join(parser.title.split()), "\n".join(line for line in lines if line)


def words_of_pdf(content: bytes) -> str:
    tool = shutil.which("pdftotext")
    if tool is None:
        raise BadInput(f"This is a PDF and `pdftotext` (poppler) is not installed. {BY_HAND}")
    try:
        done = subprocess.run([tool, "-enc", "UTF-8", "-", "-"], input=content,
                              capture_output=True, timeout=PDF_SECONDS, check=True)
    except (subprocess.SubprocessError, OSError) as error:
        raise BadInput(f"`pdftotext` cannot read this PDF: {error}. {BY_HAND}") from error
    # A word cut at the end of a line would make every quote of it fail.
    return re.sub(r"(?<=[^\W\d_])-\n(?=[^\W\d_])", "", done.stdout.decode("utf-8", "replace"))


def check_url(url: str) -> None:
    """An agent chooses the address, so it must not reach the person's own machine or network."""
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError as error:
        raise BadInput(f"{url} is not an address: {error}") from error
    if parts.scheme not in ("http", "https") or not host or parts.username is not None:
        raise BadInput(f"{url} must be an http or https address, without a user or password.")
    try:
        found = {str(item[4][0]) for item in socket.getaddrinfo(host, port or 443)}
    except (OSError, UnicodeError):
        found = {host}  # behind a proxy the names may resolve only there
    for address in found:
        try:
            public = ipaddress.ip_address(address.split("%")[0]).is_global
        except ValueError:
            public = host != "localhost" and not host.endswith((".local", ".localhost"))
        if not public:
            raise BadInput(f"{url} is inside this computer or its network. {BY_HAND}")


class _CheckedRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download(url: str) -> tuple[bytes, str, str | None]:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; micerv)",
                                    "Accept": "text/html,application/pdf,text/plain,*/*;q=0.5"})
    try:
        with build_opener(_CheckedRedirects).open(request, timeout=TIMEOUT_SECONDS) as answer:
            content = answer.read(MAX_DOWNLOAD_BYTES + 1)
            return content, answer.headers.get_content_type(), answer.headers.get_content_charset()
    except (URLError, OSError, ValueError) as error:
        raise BadInput(f"Cannot download {url}: {error}. If you can open it another way: "
                       f"{BY_HAND}") from error


def _decoded(content: bytes, charset: str | None) -> str:
    declared = CHARSET.search(content[:4096])
    for name in (charset, declared[1].decode("ascii") if declared else None, "utf-8"):
        try:
            return content.decode(name) if name else content.decode("utf-8")
        except (LookupError, UnicodeDecodeError):
            continue
    return content.decode("cp1252", "replace")


def fetch(url: str) -> tuple[str, str]:
    """The title and the text at an address."""
    check_url(url)
    content, kind, charset = _download(url)
    if len(content) > MAX_DOWNLOAD_BYTES:
        raise BadInput(f"{url} is larger than {MAX_DOWNLOAD_BYTES} bytes. {BY_HAND}")
    if kind == "application/pdf" or content.startswith(b"%PDF-"):
        title, text = "", words_of_pdf(content)
    elif kind in ("text/html", "application/xhtml+xml"):
        title, text = words_of_html(_decoded(content, charset))
    elif kind.startswith("text/") or kind in ("application/json", "application/xml"):
        title, text = "", _decoded(content, charset)
    else:
        raise BadInput(f"{url} is {kind}, which holds no text MiCerv can read. {BY_HAND}")
    if len(text.strip()) < MIN_PAGE_CHARS:
        raise BadInput(f"{url} gives almost no text: a script fills it in, or it asks for "
                       f"something first. {BY_HAND}")
    return title, text
