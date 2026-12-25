import json
import sys
import time
from io import BytesIO, TextIOWrapper

import pytest
from article_work import (
    LAW,
    SECTIONS,
    answers,
    brief,
    checks,
    dossier,
    library,
    plan,
    write_article,
)
from conftest import final_note, scene_note, valid_brief, write_json, write_scenes

from micerv.article import publish, sources, verify
from micerv.article.design import check_dossier, check_plan
from micerv.cli import main
from micerv.design import check_brief
from micerv.envelope import BadInput
from micerv.flow import article as flow_article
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


def with_claim(**changes) -> dict:
    changed = checks()["02-the-square"]
    changed["sentences"][0]["claims"][0].update(changes)
    return changed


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


def test_a_hostile_note_is_refused(run, article):
    write_scenes(article, SECTIONS)
    part = "02-the-square"
    for raw in ({"part": part}, {"part": part, "sentences": [3]}, {"part": ["x"]},
                {"part": part, "sentences": [{"n": n, "claims": 3} for n in (1, 2, 3)]},
                {"part": "../../x", "sentences": []},
                with_claim(evidence="s003"), with_claim(evidence=[{"source": ["s"], "quote": 3}])):
        assert run("verify", "note", stdin=raw)[0] == 2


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


# The finished files

@pytest.mark.parametrize("text, wrong", [
    ("La [ley](https://example.org/Ley) y [esto](https://nowhere.org/x).", "nowhere.org/x is not"),
    ("En https://example.org/Ley.", "not written as"), ("<https://example.org/Ley>", "not written"),
    ("<a href='https://x.org'>x</a>", "not written"),
    ("[x][1]\n\n[1]: https://x.org", "not written"),
    ("[x](https://example.org/Ley 'Ley')", "not written"), ("En www.example.org.", "not written")])
def test_a_link_goes_to_a_source_that_was_read(run, article, text, wrong):
    assert wrong in publish.link_problems(article, {"x": text})[0]
    good = "La [ley](https://example.org/Ley) de 2021 [sic] (y más)."
    assert publish.link_problems(article, {"x": good}) == []
    write_scenes(article, {**SECTIONS, "02-the-square": f"{text} {SECTIONS['02-the-square']}"})
    assert current(article)[0] == "draft"


def built(root, scenes=SECTIONS, notes=None):
    """The three files, with the notes of the parts that have one."""
    write_scenes(root, scenes)
    work = stages.load(root)
    parts = verify.parts(work.brief, work.scenes)
    for part, checked in (notes or checks()).items():
        if part in parts:
            verify.add_note(root, part, parts[part], checked, library(root))
    files = publish.build(work, flow_article.verified(work))
    return [(root / f).read_text("utf-8") for f in files]


def test_the_page_escapes_what_it_shows_and_lists_the_sources_used(article):
    data = {**brief(), "title": "La <b>cabina</b>", "author": "A & B"}
    data["article"]["standfirst"] = "Un <i>dato</i>"
    hostile = ("- uno\n- dos [x](javascript:alert(1))\n\n<script>alert(1)</script>\n\n##### Cinco\n"
               "Pegado **con [la *ley*](https://example.org/a_(b)) dentro**.\n\n"
               "1. primero\n2. otro")
    write_json(article / "work.json", data)
    notes = checks() | {"headline": answers("headline", "a title", "a joke")}
    markdown, html, record = built(article, {**SECTIONS, "03-x": hostile}, notes)
    assert "<h1>La &lt;b&gt;cabina&lt;/b&gt;</h1>" in html and "<h2>La cuenta</h2>" in html
    assert "<li>uno</li>" in html and "<script" not in html and "javascript:" not in html
    assert ('<h5>Cinco</h5>\n<p>Pegado <strong>con <a href="https://example.org/a_(b)">la <em>ley'
            "</em></a> dentro</strong>.</p>\n<ol><li>primero</li><li>otro</li></ol>") in html
    assert '<a href="https://example.org/Ley">Ley</a> (BOE, 2022)' in html
    assert "Noticia" not in html  # saved, and it supports nothing in the text
    assert markdown.endswith("## Fuentes\n\n- [Ley](https://example.org/Ley) (BOE, 2022)\n"
                             "- [Pleno](https://example.org/Pleno) (Ayuntamiento, 2022)\n")
    assert "- supported: some neighbours" in record and "s003: \"Algunos vecinos" in record
    assert "## 03-x\n\nNot checked." in record and "- not a claim: a question" in record


def test_the_title_of_a_page_cannot_write_in_the_article(article):
    card = sources.save(article, "https://x.org/a_(b)", "Ley](https://bad.org) <img src=x>",
                        "Algunos vecinos de Cuenca pidieron conservar la cabina", "by hand")
    source = {"id": card["id"], "publisher": "<b>_X_", "date": "2022", "primary": True, "why": "x"}
    notes = checks()
    notes["02-the-square"]["sentences"][0]["claims"][0]["evidence"][0]["source"] = card["id"]
    write_json(article / "docs/dossier.json",
               {**dossier(), "sources": [*dossier()["sources"], source]})
    files = built(article, notes=notes)
    line = (r"- [Ley\](https://bad.org) \<img src=x\>](https://x.org/a_%28b%29) (\<b\>\_X\_, 2022)")
    assert line in files[0] and line in files[2]
    assert '">Ley](https://bad.org) &lt;img src=x&gt;</a> (&lt;b&gt;_X_, 2022)' in files[1]


def test_an_article_from_right_to_left(article):
    write_json(article / "work.json", {**brief(), "language": "ar"})
    assert 'dir="rtl"' in built(article, {"01-x": "من قرر ذلك؟ البرلمان."})[1]


@pytest.mark.parametrize("change", [
    lambda w: w.brief["article"].update(standfirst="Otra"),
    lambda w: w.dossier["sources"][0].update(publisher="Otro"),
    lambda w: w.dossier.update(not_found=["quién fue"]), lambda w: w.plan.update(
        sources_heading="Otra")])
def test_an_export_is_old_when_something_it_shows_changes(article, change):
    write_scenes(article, SECTIONS)
    work = stages.load(article)
    before = publish.content_hash(work, checks())
    change(work)
    assert publish.content_hash(work, checks()) != before


def test_the_reading_and_the_verdict_belong_to_the_headline(run, article):
    write_scenes(article, SECTIONS)
    before = stages.load(article).judged
    reading = run("read", "start")[1]["data"]["id"]
    assert run("read", "next", reading)[1]["data"]["headline"] == "La cabina de la plaza"
    write_json(article / "work.json", {**brief(), "title": "Otra"})
    assert run("read", "next", reading)[0] == 2
    assert stages.load(article).judged != before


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
