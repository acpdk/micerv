"""Download a page or a PDF and keep its words. The only part of MiCerv that opens a connection."""

from __future__ import annotations

import ipaddress
import re
import shutil
import socket
import subprocess
import time
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from micerv.envelope import BadInput

TIMEOUT_SECONDS, TOTAL_SECONDS = 30, 120
READ_BYTES = 65_536
PDF_SECONDS = 60
MAX_DOWNLOAD_BYTES = 20_000_000
MIN_PAGE_CHARS = 200  # less is a cookie wall or a page that a script fills in
HIDDEN_TAGS = frozenset(("script", "style", "noscript", "template", "svg", "nav", "footer"))
INLINE_TAGS = frozenset(("a", "abbr", "b", "bdi", "cite", "code", "em", "i", "mark", "q", "s",
                         "small", "span", "strong", "sub", "sup", "time", "u", "wbr"))
INNER_NAMES = frozenset(("localhost", "local", "internal", "lan", "home", "corp", "intranet"))
NAT64 = int(ipaddress.ip_address("64:ff9b::"))
CELL_TAGS = frozenset(("td", "th"))
CHARSET = re.compile(rb"<meta[^>]{0,200}?charset=[\"']?([\w-]{1,40})", re.IGNORECASE)
BY_HAND = "Save its text in a file and use `micerv source add FILE --url URL --title TITLE`."


class _Words(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title, self.parts = "", []
        self._hidden, self._depth, self._in_title = None, 0, False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if self._hidden:
            self._depth += tag == self._hidden
        elif tag in HIDDEN_TAGS:
            self._hidden, self._depth = tag, 1
        elif tag == "title":
            self._in_title = True
        elif tag not in INLINE_TAGS:
            self.parts.append(" " if tag in CELL_TAGS else "\n")

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        if tag not in HIDDEN_TAGS:
            super().handle_startendtag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self._hidden:
            self._depth -= tag == self._hidden
            self._hidden = self._hidden if self._depth else None
        elif tag == "title":
            self._in_title = False
        elif tag not in INLINE_TAGS:
            self.parts.append(" " if tag in CELL_TAGS else "\n")

    def handle_data(self, data: str) -> None:
        if self._in_title:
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


def check_form(url: str) -> str:
    """The host of an address that may be written down as a source."""
    try:
        parts = urlsplit(url)
        host, _ = parts.hostname, parts.port
    except ValueError as error:
        raise BadInput(f"{url} is not an address: {error}") from error
    if parts.scheme not in ("http", "https") or not host or parts.username is not None:
        raise BadInput(f"{url} must be an http or https address, without a user or password.")
    return host.rstrip(".")


def check_url(url: str) -> None:
    """An agent chooses the address, so it must not reach the person's own machine or network."""
    host = check_form(url)
    try:
        found = {str(item[4][0]) for item in socket.getaddrinfo(host, None)}
        public = all(map(_is_public, found))
    except (OSError, UnicodeError):
        # Behind a proxy the names may resolve only there: then the name itself must be public.
        last = host.rpartition(".")[2]
        public = "." in host and not last.isdigit() and not last.startswith("0x") \
            and last not in INNER_NAMES and not host.endswith(".home.arpa")
    if not public:
        raise BadInput(f"{url} is inside this computer or its network. {BY_HAND}")


def _is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address.partition("%")[0])
    if ip.version == 6 and (int(ip) >> 32 in (0, NAT64 >> 32) or ip.ipv4_mapped):
        ip = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)  # an IPv4 address written as IPv6
    return ip.is_global and not ip.is_multicast


class _CheckedRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _in_ascii(url: str) -> str:
    """The address as the network wants it: /wiki/España is typed like that and sent otherwise."""
    parts = urlsplit(url)
    host = parts.hostname.encode("idna").decode("ascii") if not parts.netloc.isascii() \
        else parts.netloc
    if not parts.netloc.isascii() and parts.port:
        host += f":{parts.port}"
    return urlunsplit((parts.scheme, host, quote(parts.path, safe="/%:@!$&'()*+,;=~"),
                       quote(parts.query, safe="/%:@!$&'()*+,;=~?"), ""))


def _download(url: str) -> tuple[bytes, str, str | None]:
    try:
        request = Request(_in_ascii(url), headers={
            "User-Agent": "Mozilla/5.0 (compatible; micerv)", "Accept-Encoding": "identity",
            "Accept": "text/html,application/pdf,text/plain,*/*;q=0.5"})
        with build_opener(_CheckedRedirects).open(request, timeout=TIMEOUT_SECONDS) as answer:
            headers, content = answer.headers, _read_in_time(answer, url)
    except (HTTPException, OSError, ValueError) as error:
        raise BadInput(f"Cannot download {url}: {error or type(error).__name__}. If you can open "
                       f"it another way: {BY_HAND}") from error
    if headers.get("Content-Encoding", "identity").lower() != "identity":
        raise BadInput(f"{url} comes compressed, although it was asked not to. {BY_HAND}")
    length = headers.get("Content-Length", "")
    if length.isdecimal() and len(content) < int(length):
        raise BadInput(f"{url} was cut before its end. Try again.")
    return content, headers.get_content_type(), headers.get_content_charset()


def _read_in_time(answer, url: str) -> bytes:
    """The timeout of a socket is for each read; this one is for all of them."""
    deadline, content = time.monotonic() + TOTAL_SECONDS, bytearray()
    while piece := answer.read1(READ_BYTES):
        content += piece
        if len(content) > MAX_DOWNLOAD_BYTES:
            raise BadInput(f"{url} is larger than {MAX_DOWNLOAD_BYTES} bytes. {BY_HAND}")
        if time.monotonic() > deadline:
            raise BadInput(f"{url} takes more than {TOTAL_SECONDS} seconds. {BY_HAND}")
    return bytes(content)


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
