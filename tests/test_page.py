"""Downloading a source and reading its words."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from article_work import LAW, write_article

from micerv.article import page, sources
from micerv.cli import main
from micerv.envelope import BadInput


def test_html_gives_the_words_a_reader_sees():
    title, text = page.words_of_html(
        "<html><head><title>La  ley</title><style>p{}</style></head><body><nav>Menú</nav>"
        "<p>Quedaban <b>14.824</b> cabinas&nbsp;en España.</p><script>x()</script>"
        "<table><tr><td>2021</td><td>14.824</td></tr></table><footer>Pie<p>más</footer>"
        "<p>Final</p></body></html>")
    assert title == "La ley"
    assert text.splitlines() == ["Quedaban 14.824 cabinas en España.", "2021 14.824", "Final"]


@pytest.mark.parametrize("url", [
    "file:///etc/passwd", "ftp://example.org/x", "http://127.0.0.1/", "http://localhost:80/",
    "http://169.254.169.254/latest", "http://[::1]/", "http://192.168.1.1/", "http://10.0.0.1",
    "https://user:pass@example.org/", "http://", "http://example.org:99999999/", "x",
    "http://[::ffff:10.0.0.1]/", "http://[64:ff9b::a00:1]/",
    "http://[::127.0.0.1]/", "http://224.0.0.1/", "http://localhost./", "http://127.1/"])
def test_the_command_does_not_open_the_persons_own_network(url):
    with pytest.raises(BadInput):
        page.check_url(url)


@pytest.fixture
def no_dns(monkeypatch):
    def fail(*args):
        raise OSError("no such name")
    monkeypatch.setattr(page.socket, "getaddrinfo", fail)


@pytest.mark.parametrize("host, allowed", [
    ("example.org", True), ("españa.es", True), ("localhost", False), ("printer", False),
    ("db.internal", False), ("nas.lan", False), ("x.home.arpa", False), ("nas.local.", False),
    ("127.0.0.1", False), ("0x7f.1", False), ("1.0x7f000001", False)])
def test_without_names_the_name_itself_must_be_public(no_dns, host, allowed):
    if allowed:
        page.check_url(f"https://{host}/")
    else:
        with pytest.raises(BadInput):
            page.check_url(f"https://{host}/")


def test_an_address_in_any_script_can_be_asked_for():
    assert page._in_ascii("https://españa.es:8080/wiki/Año 1?q=ñ&b=%20#x") == \
        "https://xn--espaa-rta.es:8080/wiki/A%C3%B1o%201?q=%C3%B1&b=%20"


PAGES = {
    "/law": ("text/html; charset=iso-8859-1",
             f"<title>Ley</title><p>{LAW * 2}</p>".encode("latin-1")),
    "/meta": ("text/html", f'<meta charset="iso-8859-1"><p>{LAW * 2}</p>'.encode("latin-1")),
    "/text": ("text/plain; charset=utf-8", (LAW * 2).encode()),
    "/empty": ("text/html", b"<p>x</p>"),
    "/a%C3%B1o": ("text/plain; charset=utf-8", (LAW * 2).encode()),
    "/image": ("image/png", b"x" * 300), "/broken.pdf": ("application/pdf", b"%PDF-nothing")}


RAW = {
    "/garbage": b"nothing\r\n\r\n",
    "/short": b"HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 9999\r\n\r\n"
              + b"word " * 100,
    "/gzip": b"HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Encoding: gzip\r\n\r\n"
             + b"word " * 100}


@pytest.fixture
def site(monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/away":
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest")
                self.end_headers()
                return
            if self.path in RAW:
                self.wfile.write(RAW[self.path])
                return
            if self.path not in PAGES:
                self.send_error(404)
                return
            kind, body = PAGES[self.path]
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address, real = f"http://127.0.0.1:{server.server_port}", page.check_url
    monkeypatch.setattr(page, "check_url", lambda u: None if u.startswith(address) else real(u))
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    yield address
    server.shutdown()
    server.server_close()


def test_a_page_is_downloaded_with_its_words(site, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(write_article(tmp_path))
    assert main(["source", "fetch", f"{site}/law"]) == 0
    answer = json.loads(capsys.readouterr().out)["data"]
    assert answer["title"] == "Ley" and answer["got"] == "downloaded"
    assert "Artículo 1." in sources.read(tmp_path, answer["id"], 0)["text"]
    for path in ("meta", "text", "año"):
        assert "Artículo 1." in page.fetch(f"{site}/{path}")[1]


@pytest.mark.parametrize("path, reason", [
    ("/none", "Cannot download"), ("/empty", "almost no text"), ("/image", "image/png"),
    ("/broken.pdf", "pdf"), ("/away", "inside this computer"),
    ("/garbage", "Cannot download"), ("/short", "cut before|Cannot download"),
    ("/gzip", "compressed")])
def test_a_page_that_cannot_be_read_is_refused(site, path, reason):
    with pytest.raises(BadInput, match=f"(?i){reason}"):
        page.fetch(f"{site}{path}")


def test_a_page_too_large_is_refused(site, monkeypatch):
    monkeypatch.setattr(page, "MAX_DOWNLOAD_BYTES", 100)
    with pytest.raises(BadInput, match="larger than"):
        page.fetch(f"{site}/law")




def test_a_download_has_a_limit_of_time(site, monkeypatch):
    monkeypatch.setattr(page, "TOTAL_SECONDS", -1)
    with pytest.raises(BadInput, match="takes more than"):
        page.fetch(f"{site}/law")
    asked = []
    monkeypatch.setattr(page, "TIMEOUT_SECONDS", 7)
    monkeypatch.setattr(page.socket, "create_connection",
                        lambda *a, **k: asked.append(a[1]) or (_ for _ in ()).throw(OSError("x")))
    with pytest.raises(BadInput):
        page.fetch(f"{site}/law")
    assert asked == [7]


def test_a_page_with_endless_hidden_tags_takes_no_time():
    started = time.monotonic()
    assert page.words_of_html("<nav>" * 200_000 + "x")[1] == ""
    assert page.words_of_html("<svg/><nav><nav>a</nav>b</nav><p>c</p>")[1] == "c"
    assert time.monotonic() - started < 5


def test_a_source_by_hand_may_be_only_a_part(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(write_article(tmp_path))
    (tmp_path / "law.txt").write_text(LAW, encoding="utf-8")
    assert main(["source", "add", "law.txt", "--title", "Ley", "--excerpt"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["got"] == "by hand, only a part"
