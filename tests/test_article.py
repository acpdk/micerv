import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO, TextIOWrapper

import pytest
from article_work import (
    LAW,
    SECTIONS,
    brief,
    checks,
    dossier,
    library,
    plan,
    write_article,
)
from conftest import final_note, scene_note, valid_brief, write_json, write_scenes

from micerv.article import page, publish, sources, verify
from micerv.article.design import check_dossier, check_plan
from micerv.cli import main
from micerv.design import check_brief
from micerv.envelope import BadInput
from micerv.flow import guard, stages
from micerv.reader import session


@pytest.fixture
def article(tmp_path):
    return write_article(tmp_path)


@pytest.fixture
def run(article, capsys, monkeypatch):
    monkeypatch.chdir(article)

    def call(*args, stdin=None):
        raw = json.dumps(stdin, ensure_ascii=False).encode()
        monkeypatch.setattr(sys, "stdin", TextIOWrapper(BytesIO(raw), encoding="utf-8"))
        code = main(list(args))
        return code, json.loads(capsys.readouterr().out)
    return call


def current(root):
    stage, problems = stages.evaluate(stages.load(root))
    return (stage.id if stage else None), problems


def note_problems(root, part, note, text=None):
    text = verify.plain(text or SECTIONS[part])
    return verify.note_problems(note, part, text, library(root))


def with_claim(**changes) -> dict:
    note = checks()["02-the-square"]
    return {**note, "claims": [{**note["claims"][0], **changes}]}


# The stages

def test_an_article_walks_every_stage(run, article):
    assert current(article)[0] == "draft"
    write_scenes(article, SECTIONS)
    assert current(article)[0] == "facts"
    for part, note in checks().items():
        assert run("verify", "next")[1]["data"]["part"] == part
        assert run("verify", "note", stdin=note)[0] == 0
    assert run("verify", "next")[1]["data"]["step"] == "done"
    assert current(article)[0] == "reading"
    reading = run("read", "start")[1]["data"]["id"]
    step = run("read", "next", reading)[1]["data"]
    assert step["reader"] == "vecinos" and "headline" in step["task"]
    for name, text in SECTIONS.items():
        opens = [{"id": "q", "question": "Why?", "quote": "quedaban 14.824 cabinas"}]
        closes = [{"id": "q", "quote": "pidieron conservar la suya"}]
        note = scene_note(name, text, **({"opens": opens} if name.startswith("01") else
                                         {"closes": closes}))
        assert run("read", "note", reading, stdin=note)[0] == 0
    final = final_note(conflicts=[])
    final["ending"]["quote"] = "quién se acuerda ahora"
    assert "headline" in run("read", "next", reading)[1]["data"]["task"]
    assert run("read", "note", reading, stdin=final)[0] == 0
    assert current(article)[0] == "guardian"
    strongest = [{"scene": s, "quote": q, "why": "x"} for s, q in (
        ("01-the-count", "quedaban 14.824 cabinas"), ("01-the-count", "dejó de ser obligatorio"),
        ("02-the-square", "pidieron conservar la suya"))]
    assert run("judge", stdin={"verdict": "accept", "by": "x", "findings": [],
                               "strongest": strongest})[0] == 0
    assert current(article)[0] == "delivery"
    files = run("export")[1]["data"]["files"]
    assert [f.rsplit("/")[-1] for f in files] == [
        "la-cabina-de-la-plaza.md", "la-cabina-de-la-plaza.html",
        "la-cabina-de-la-plaza-checked.md"]
    assert current(article) == (None, [])


def test_a_changed_section_or_headline_is_checked_again(run, article):
    write_scenes(article, SECTIONS)
    for note in checks().values():
        run("verify", "note", stdin=note)
    assert current(article)[0] == "reading"
    changed = SECTIONS["02-the-square"].replace("Algunos", "Todos los")
    write_scenes(article, {"02-the-square": changed})
    assert current(article) == ("facts", [
        "02-the-square: nobody has checked it as it is now; a micerv-checker does it "
        "(`micerv verify next`)"])
    standfirst = brief()
    standfirst["article"]["standfirst"] = "Quedaban 14.824."
    write_json(article / "work.json", standfirst)
    assert current(article)[1][0].startswith("headline")


def test_a_claim_that_does_not_stand_stops_the_article(run, article):
    write_scenes(article, SECTIONS)
    for part, note in checks().items():
        if part == "02-the-square":
            note = with_claim(verdict="beyond", why="The source says some, not all.")
        run("verify", "note", stdin=note)
    stage, problems = current(article)
    assert stage == "facts"
    assert problems[0].startswith("02-the-square: beyond, \"Algunos vecinos")
    assert run("check", "facts")[0] == 1


def test_the_text_waits_for_the_plan(article):
    def refused(name):
        return guard.reason_to_refuse(article, {"file_path": str(article / f"text/{name}.md")})
    assert refused("01-the-count") is None
    assert "not a section" in refused("09-other")
    (article / "docs/plan.json").unlink()
    assert "locked until the dossier and the plan" in refused("01-the-count")


def test_each_kind_of_work_has_its_own_checks(run, article):
    assert "dossier, plan, facts" in run("check", "soul")[1]["summary"]
    assert run("memory", "next")[0] == 2
    write_json(article / "work.json", valid_brief())
    assert run("source", "list")[0] == 2


# The brief, the dossier and the plan

@pytest.mark.parametrize("change, problem", [
    ({"question": " "}, "'question' is empty"), ({"first_hand": "I saw it"}, "'first_hand'"),
    ({"standfirst": ""}, "'standfirst' is empty")])
def test_the_brief_of_an_article(change, problem):
    data = brief()
    assert check_brief(data) == []
    data["article"].update(change)
    assert problem in check_brief(data)[0]


def _dossier_problems(root, change):
    data = dossier()
    change(data)
    return " ".join(check_dossier(data, library(root)))


@pytest.mark.parametrize("change, problem", [
    (lambda d: d["facts"][0]["evidence"][0].update(quote="quedaban 15.000 cabinas"),
     "'count': the quote is not in s001"),
    (lambda d: d["facts"][0]["evidence"][0].update(source="s009"), "there is no source 's009'"),
    (lambda d: d["facts"][0].update(evidence=[]), "with at least one"),
    (lambda d: d["facts"].pop(), "at least 5"),
    (lambda d: d.update(against=[]), "'against' needs"),
    (lambda d: d["sources"].pop(), "'s003' is not in 'sources'"),
    (lambda d: d["sources"][2].update(id="s001"), "'sources' needs at least 3"),
    (lambda d: [s.update(publisher="BOE") for s in d["sources"]], "at least 2 publishers"),
    (lambda d: [s.update(primary=False) for s in d["sources"]], "at least one source is primary"),
    (lambda d: d["sources"][0].update(primary="yes"), "'primary' is true for"),
    (lambda d: d["against"][0].update(id="law"), "'law' is used twice"),
    (lambda d: d.pop("not_found"), "'not_found'")])
def test_a_dossier_quotes_what_was_saved(article, change, problem):
    assert check_dossier(dossier(), library(article)) == []
    assert problem in _dossier_problems(article, change)


@pytest.mark.parametrize("change, problem", [
    (lambda p: p["sections"][0].update(facts=["ghosts"]), "the dossier has no 'ghosts'"),
    (lambda p: p["sections"][1].update(facts=["calls"]), "tells anything of 'against'"),
    (lambda p: p["sections"][1].update(facts=[]), "the list of ids"),
    (lambda p: p["decisions"][1].update(chosen="Otro"), "is not the 'title'"),
    (lambda p: p["decisions"][1].update(chosen="Uno"), "on its own obvious list"),
    (lambda p: p["decisions"].pop(0), "decision 'angle' is missing"),
    (lambda p: p["sections"].pop(), "at least 2"),
    (lambda p: p["sections"][0].update(words=1), "add up to 201"),
    (lambda p: p["sections"][0].update(id="03-x"), "in reading order"),
    (lambda p: p.pop("rules"), "'rules' needs"),
    (lambda p: p["language"].pop("foreign"), "'foreign' must be a list"),
    (lambda p: p.pop("answer"), "'answer' is empty")])
def test_a_plan_stands_on_the_dossier(change, problem):
    assert check_plan(plan(), dossier(), brief()) == []
    data = plan()
    change(data)
    assert problem in " ".join(check_plan(data, dossier(), brief()))


# The checker's note

def test_no_sentence_is_skipped(article):
    note = checks()["02-the-square"]
    assert note_problems(article, "02-the-square", note) == []
    note["rest"] = note["rest"][1:]
    assert note_problems(article, "02-the-square", note) == [
        "not checked: \"¿y quién se acuerda ahora de ellas\""]


def test_a_piece_of_a_sentence_does_not_cover_it(article):
    note = with_claim(quote="Algunos vecinos de Cuenca")
    assert "not checked: \"algunos vecinos" in note_problems(article, "02-the-square", note)[0]


@pytest.mark.parametrize("change, problem", [
    ({"quote": "Todos los vecinos de Cuenca"}, "not in the article"),
    ({"evidence": [{"source": "s003", "quote": "Todos los vecinos de Cuenca"}]}, "not in s003"),
    ({"evidence": []}, "with at least one"), ({"verdict": "true"}, "'verdict' is one of"),
    ({"verdict": "false"}, "'false' needs 'why'"), ({"verdict": "unsupported"}, "needs 'why'")])
def test_a_claim_without_its_evidence_is_refused(article, change, problem):
    assert problem in note_problems(article, "02-the-square", with_claim(**change))[0]


def test_a_claim_with_no_source_needs_only_the_reason(article):
    note = with_claim(verdict="unsupported", why="Nobody says it.", evidence=[])
    assert note_problems(article, "02-the-square", note) == []


def _one_claim(text: str, quote: str, **more) -> tuple[dict, str]:
    return {"part": "x", "rest": [], "claims": [
        {"quote": text, "verdict": "supported", "evidence": [{"source": "s001", "quote": quote}],
         **more}]}, text


@pytest.mark.parametrize("text, holds", [
    ("Quedaban 14,824 cabinas en España.", True), ("Quedaban 14 824 cabinas en España.", True),
    ("Quedaban 14.284 cabinas en España.", False), ("En 2022 quedaban 14.824 cabinas.", False),
    ("Quedaban casi 15.000 cabinas en España.", False)])
def test_a_number_is_in_the_quote_or_is_explained(article, text, holds):
    evidence = "En 2021 quedaban 14.824 cabinas en España"
    note, _ = _one_claim(text, evidence)
    problems = note_problems(article, "x", note, text)
    assert (problems == []) is holds
    assert holds or "the evidence does not hold" in problems[0]
    note, _ = _one_claim(text, evidence, how="rounded")
    assert note_problems(article, "x", note, text) == []


def test_two_numbers_together_are_two():
    assert verify._numbers("en 1984 200 personas, 12 345,6 y 3.5") == {"1984", "200", "123456",
                                                                       "35"}


def test_words_in_quotation_marks_are_the_ones_said(article):
    said = "«Nadie las usaba ya», contó la portavoz."
    note, _ = _one_claim(said, "x")
    note["claims"][0]["evidence"] = [{"source": "s002", "quote": "«Nadie las usaba ya», contó"}]
    assert note_problems(article, "x", note, said) == []
    twisted = said.replace("usaba ya", "quería ya")
    note["claims"][0]["quote"] = twisted
    assert "in quotation marks" in note_problems(article, "x", note, twisted)[0]


def test_a_number_cannot_hide_among_the_opinions(article):
    text = "Quedaban 14.824 cabinas en España."
    note = {"part": "x", "claims": [], "rest": [{"quote": text, "why": "known"}]}
    assert "it holds a number" in note_problems(article, "x", note, text)[0]
    text = "Las cabinas de la plaza se quitaron todas. 1999."
    note, _ = _one_claim("Las cabinas de la plaza se quitaron todas", "En 2021 quedaban 14.824")
    assert "the number 1999 is in no claim" in note_problems(article, "x", note, text)[0]


def test_a_point_inside_a_number_does_not_cut_the_sentence():
    text = "Quedaban 14.824 cabinas. ¿Seguro? Sí, el 3.5 % más."
    spans = verify._sentences(text, verify.normalise(text))
    assert [verify.normalise(text)[a:b] for a, b in spans] == [
        "quedaban 14.824 cabinas", "¿seguro", "sí, el 3.5 % más"]


def test_what_the_person_lived_is_a_source(article):
    text = "Yo llamaba a mi madre desde la cabina."
    note, _ = _one_claim(text, "x")
    note["claims"][0]["evidence"] = [{"source": "author", "quote": "Yo llamaba a mi madre"}]
    assert note_problems(article, "x", note, text) == []


def test_a_hostile_note_is_refused_and_a_damaged_one_does_not_count(run, article):
    write_scenes(article, SECTIONS)
    for raw in ({"part": "02-the-square"}, {"part": "02-the-square", "claims": [3], "rest": []},
                {"part": ["x"]}, {"part": "../../x", "claims": [], "rest": []},
                with_claim(evidence="s003"), with_claim(evidence=[{"source": ["s"], "quote": 3}])):
        assert run("verify", "note", stdin=raw)[0] == 2
    run("verify", "note", stdin=checks()["02-the-square"])
    path = article / ".micerv/checks/02-the-square.json"
    record = json.loads(path.read_text("utf-8"))
    record["note"]["claims"][0]["evidence"][0]["quote"] = "lo que nadie dijo nunca"
    write_json(path, record)
    assert any(p.startswith("02-the-square: nobody") for p in current(article)[1])


def test_only_a_secondary_source_is_a_warning(run, article):
    write_scenes(article, SECTIONS)
    note = with_claim(evidence=[{"source": "s002", "quote": "contó la portavoz"}])
    run("verify", "note", stdin=note)
    assert "only a secondary source" in run("check", "facts")[1]["warnings"][0]


# The sources

def test_a_source_is_found_by_its_words(article):
    found = sources.search(article, ["REGIDOR", "cabinas"])
    assert found == []
    [hit] = sources.search(article, ["articulo cabinas"])
    assert hit["source"] == "s001" and "Artículo 1" in hit["text"]
    assert sources.search(article, ["cabina"], only="s003")[0]["source"] == "s003"
    with pytest.raises(BadInput):
        sources.search(article, [" "])


def test_a_long_source_is_read_in_pieces(article):
    text = "".join(f"palabra{n} " for n in range(3000))
    card = sources.save(article, "", "Largo", text, sources.BY_HAND)
    first = sources.read(article, card["id"], 0)
    rest, piece = first["text"], first
    while piece["next_at"] is not None:
        piece = sources.read(article, card["id"], piece["next_at"])
        rest += piece["text"]
    assert rest == text.strip()
    for word in ("palabra0", "palabra1499", "palabra2999"):
        assert word in sources.search(article, [word], only=card["id"])[0]["text"]


def test_a_source_has_a_limit(article, monkeypatch):
    with pytest.raises(BadInput):
        sources.save(article, "", "x", " ", sources.BY_HAND)
    monkeypatch.setattr(sources, "MAX_SOURCE_CHARS", 10)
    with pytest.raises(BadInput):
        sources.save(article, "", "x", "a" * 11, sources.BY_HAND)
    monkeypatch.setattr(sources, "MAX_SOURCES", 3)
    with pytest.raises(BadInput):
        sources.save(article, "", "x", "a" * 9, sources.BY_HAND)


def test_a_source_by_hand_says_so(run, article, tmp_path):
    (tmp_path / "law.txt").write_text(LAW, encoding="utf-8")
    code, answer = run("source", "add", "law.txt", "--title", "Ley")
    assert code == 0 and answer["data"]["got"] == "by hand" and answer["warnings"]
    assert run("source", "add", "law.txt", "--title", "x", "--url", "file:///etc/passwd")[0] == 2
    assert run("source", "read", "s004")[1]["data"]["text"] == LAW
    assert run("source", "read", "../work")[0] == 2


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
    "https://user:pass@example.org/", "http://", "http://example.org:99999999/", "x"])
def test_the_command_does_not_open_the_persons_own_network(url):
    with pytest.raises(BadInput):
        page.check_url(url)


PAGES = {
    "/law": ("text/html; charset=iso-8859-1",
             f"<title>Ley</title><p>{LAW * 2}</p>".encode("latin-1")),
    "/meta": ("text/html", f'<meta charset="iso-8859-1"><p>{LAW * 2}</p>'.encode("latin-1")),
    "/text": ("text/plain; charset=utf-8", (LAW * 2).encode()),
    "/empty": ("text/html", b"<p>x</p>"),
    "/image": ("image/png", b"x" * 300), "/broken.pdf": ("application/pdf", b"%PDF-nothing")}


@pytest.fixture
def site(monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/away":
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest")
                self.end_headers()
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


def test_a_page_is_downloaded_with_its_words(run, article, site):
    code, answer = run("source", "fetch", f"{site}/law")
    assert code == 0 and answer["data"]["title"] == "Ley" and answer["data"]["got"] == "downloaded"
    assert "Artículo 1." in sources.read(article, "s004", 0)["text"]
    assert "Artículo 1." in page.fetch(f"{site}/meta")[1]
    assert "Artículo 1." in page.fetch(f"{site}/text")[1]


@pytest.mark.parametrize("path, reason", [
    ("/none", "Cannot download"), ("/empty", "almost no text"), ("/image", "image/png"),
    ("/broken.pdf", "pdf"), ("/away", "inside this computer")])
def test_a_page_that_cannot_be_read_is_refused(site, path, reason):
    with pytest.raises(BadInput, match=f"(?i){reason}"):
        page.fetch(f"{site}{path}")


def test_a_page_too_large_is_refused(site, monkeypatch):
    monkeypatch.setattr(page, "MAX_DOWNLOAD_BYTES", 100)
    with pytest.raises(BadInput, match="larger than"):
        page.fetch(f"{site}/law")


# The finished files

def test_a_link_goes_to_a_source_that_was_read(article):
    scenes = {"01-the-count": "La [ley](https://example.org/Ley) y [esto](https://nowhere.org/x)."}
    assert publish.link_problems(article, scenes) == [
        "01-the-count: the link https://nowhere.org/x is not the address of a saved source"]
    assert verify.plain(scenes["01-the-count"]) == "La ley y esto."


def test_the_page_escapes_what_it_shows_and_lists_the_sources_used(article):
    data = {**brief(), "title": "La <b>cabina</b>", "author": "A & B"}
    data["article"]["standfirst"] = "Un <i>dato</i>"
    hostile = "- uno\n- dos [x](javascript:alert(1))\n\n<script>alert(1)</script>"
    scenes = {**SECTIONS, "03-x": hostile}
    files = publish.build(article, data, dossier(), plan(), scenes, checks())
    html = (article / files[1]).read_text("utf-8")
    assert "<h1>La &lt;b&gt;cabina&lt;/b&gt;</h1>" in html and "<h2>La cuenta</h2>" in html
    assert "<li>uno</li>" in html and "<script" not in html and "javascript:" not in html
    assert '<a href="https://example.org/Ley">Ley</a> (BOE, 2022)' in html
    assert "Noticia" not in html  # saved, and it supports nothing in the text
    markdown = (article / files[0]).read_text("utf-8")
    assert markdown.endswith("## Fuentes\n\n- [Ley](https://example.org/Ley) (BOE, 2022)\n"
                             "- [Pleno](https://example.org/Pleno) (Ayuntamiento, 2022)\n")
    record = (article / files[2]).read_text("utf-8")
    assert "supported: \"Algunos vecinos" in record and "s003: \"Algunos vecinos" in record


def test_a_reading_of_a_story_keeps_its_questions(text):
    reading = session.start(text, text / "text", "r", False)["id"]
    step = session.next_step(text, reading)
    assert step["task"] == session.SCENE_TASK and "reader" not in step


def test_large_sources_do_not_stall_the_hook(article):
    big = "palabra corriente " * 50_000
    for _ in range(5):
        sources.save(article, "", "Grande", big, sources.BY_HAND)
    write_scenes(article, SECTIONS)
    started = time.monotonic()
    assert current(article)[0] == "facts"
    assert time.monotonic() - started < 5
