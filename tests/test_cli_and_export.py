import io
import json
import shutil
import sys
import zipfile
from random import Random
from xml.etree import ElementTree

import pytest
from conftest import (
    SCENES,
    final_note,
    first_note,
    second_note,
    valid_brief,
    write_json,
    write_scenes,
)

from micerv.cli import main
from micerv.envelope import BadInput
from micerv.export import build, slug
from micerv.work import read_scenes


def feed(monkeypatch, raw: bytes):
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(raw)))


def run(capsys, *arguments):
    code = main(list(arguments))
    return code, json.loads(capsys.readouterr().out)


def test_every_answer_is_one_envelope_with_its_exit_code(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    code, answer = run(capsys, "flow", "next")
    assert code == 2 and "micerv init" in answer["summary"]
    assert run(capsys, "init")[0] == 0
    code, answer = run(capsys, "flow", "next")
    assert code == 1 and answer["data"]["stage"] == "brief"
    assert set(answer) == {"ok", "summary", "data", "warnings", "next"}
    assert run(capsys, "init")[0] == 2
    assert run(capsys, "read", "start")[0] == 2
    assert run(capsys, "check", "outline")[0] in (1, 2)


def test_broken_input_is_exit_2(text, monkeypatch, capsys):
    monkeypatch.chdir(text)
    assert run(capsys, "read", "start")[1]["data"]["id"] == "r001"
    for raw, reason in ((b"", "not valid JSON"), (b"{", "not valid JSON"), (b"[]", "one JSON"),
                        (b"[" * 100_000, "not valid JSON"), (b"\xff{}", "not UTF-8"),
                        (b" " * 5_000_001, "larger"), (b"\xef\xbb\xbf{}", "was not saved")):
        feed(monkeypatch, raw)
        code, answer = run(capsys, "read", "note", "r001")
        assert code == 2 and reason in answer["summary"]


def test_a_hook_takes_any_bytes(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    feed(monkeypatch, b"\xff")
    assert main(["flow", "hook", "--event", "Stop"]) == 0
    assert capsys.readouterr().out == ""


def test_a_damaged_record_is_exit_2(text, monkeypatch, capsys):
    monkeypatch.chdir(text)
    run(capsys, "read", "start")
    (text / ".micerv/readings/r001.json").write_text("{}", encoding="utf-8")
    code, answer = run(capsys, "read", "report", "r001")
    assert code == 2 and "shape" in answer["summary"]


def test_checks_that_have_nothing_to_check_do_not_pass(work, monkeypatch, capsys):
    monkeypatch.chdir(work)
    assert run(capsys, "check", "prose")[0] == 2
    write_json(work / "work.json", {"kind": "short-story"})
    code, answer = run(capsys, "check", "outline")
    assert code == 1 and "target_words" in " ".join(answer["data"]["problems"])


def test_calibrate_scores_only_the_text_that_was_read(text, monkeypatch, capsys):
    monkeypatch.chdir(text)
    run(capsys, "read", "start")
    for note in (first_note(), second_note(), final_note()):
        feed(monkeypatch, json.dumps(note).encode())
        assert run(capsys, "read", "note", "r001")[0] == 0
    write_json(text / "key.json", {})
    assert "no planted" in run(capsys, "calibrate", "r001", "key.json")[1]["summary"]
    write_json(text / "key.json", {"planted": [{"id": "a", "scene": "01-the-key",
                                                "quote": "Marta tiene doce"}]})
    assert run(capsys, "calibrate", "r001", "key.json")[0] == 0
    write_scenes(text, {"01-the-key": SCENES["01-the-key"] + " Fin."})
    assert "changed" in run(capsys, "calibrate", "r001", "key.json")[1]["summary"]


@pytest.mark.parametrize("make", [
    lambda text, outside: (text / "text/03-link.md").symlink_to(outside),
    lambda text, outside: ((text / "text").rename(text / "real"),
                           (text / "text").symlink_to(text / "real")),
    lambda text, outside: (text / ".micerv").symlink_to(outside.parent),
    lambda text, outside: (text / "text/03-pipe.md").mkdir()])
@pytest.mark.skipif(sys.platform == "win32", reason="links need a privilege on Windows")
def test_links_are_not_followed(text, tmp_path_factory, monkeypatch, capsys, make):
    outside = tmp_path_factory.mktemp("outside") / "secret"
    outside.write_text("SECRET", encoding="utf-8")
    make(text, outside)
    monkeypatch.chdir(text)
    assert run(capsys, "read", "start")[0] == 2
    assert [p.name for p in outside.parent.iterdir()] == ["secret"]


@pytest.mark.skipif(sys.platform == "win32", reason="links need a privilege on Windows")
def test_an_export_never_writes_through_a_link(tmp_path, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "bashrc"
    outside.write_text("precious", encoding="utf-8")
    (tmp_path / "build").mkdir()
    (tmp_path / "build/la-llave-el-armario.md").symlink_to(outside)
    with pytest.raises(BadInput, match="changed after"):
        build(tmp_path, valid_brief(), SCENES)
    assert outside.read_text(encoding="utf-8") == "precious"


def test_files_of_an_editor_are_not_scenes(text):
    (text / "text/.#01-the-key.md").write_text("x", encoding="utf-8")
    assert list(read_scenes(text / "text")) == list(SCENES)


def test_a_file_the_person_edited_is_not_overwritten(tmp_path):
    [markdown, _] = build(tmp_path, valid_brief(), SCENES)
    build(tmp_path, valid_brief(), {**SCENES, "03-more": "Más."})
    (tmp_path / markdown).write_text("My own ending.", encoding="utf-8")
    with pytest.raises(BadInput, match="Rename it"):
        build(tmp_path, valid_brief(), SCENES)
    assert (tmp_path / markdown).read_text(encoding="utf-8") == "My own ending."


def test_names_that_a_disk_refuses():
    assert len(slug("a" * 300)) == 60
    assert slug("Con") == "con-text"
    assert slug("../..") == "work"


def page_of(folder, text):
    [_, epub] = build(folder, {**valid_brief(), "title": f"T{text[:9]}"}, {"01-a": text})
    with zipfile.ZipFile(folder / epub) as book:
        pages = [book.read(n) for n in book.namelist()[1:]]
    for page in pages:
        ElementTree.fromstring(page)
    return pages[-1].decode().split("</h1>")[1].split("</body>")[0]


@pytest.mark.parametrize(("text", "expected"), [
    ("***Nunca***, dijo.", "<p><strong><em>Nunca</em></strong>, dijo.</p>"),
    ("**a *b* c**", "<p><strong>a <em>b</em> c</strong></p>"),
    ("*a **b** c*", "<p><em>a <strong>b</strong> c</em></p>"),
    ("2 * 3 * 4", "<p>2 * 3 * 4</p>"),
    ("Uno.\n\n* * *\n\nDos.", "<p>Uno.</p><hr/><p>Dos.</p>"),
    ("—Hola.\n—Adiós.\nY calló.", "<p>—Hola.</p><p>—Adiós. Y calló.</p>"),
    ("a\x08b", "<p>ab</p>")])
def test_markdown_in_the_epub(tmp_path, text, expected):
    assert page_of(tmp_path, text) == expected


def test_no_text_makes_an_invalid_page(tmp_path):
    random = Random(20261224)
    pieces = ["*", "**", "***", "_", "a", " ", "\n", "\n\n", "<b>", "&", "]]>", "\x00", "—", "-"]
    for _ in range(500):
        page_of(tmp_path, "x" + "".join(random.choices(pieces, k=12)))
        shutil.rmtree(tmp_path / "build")


def test_a_wrong_scene_name_or_encoding_is_exit_2(text, monkeypatch, capsys):
    monkeypatch.chdir(text)
    (text / "text/notes.md").write_text("x", encoding="utf-8")
    assert "rename notes.md" in run(capsys, "read", "start")[1]["summary"]
    (text / "text/notes.md").unlink()
    (text / "text/03-bad.md").write_bytes(b"\xff\xfe\x00")
    assert run(capsys, "read", "start")[0] == 2


def test_the_epub_is_valid_xml_with_the_text_escaped(tmp_path):
    scenes = {**SCENES, "03-odd": "Uno <b> & dos.\n\n*Tres* y **cuatro**."}
    [_, epub] = build(tmp_path, valid_brief(), scenes)
    with zipfile.ZipFile(tmp_path / epub) as book:
        first = book.infolist()[0]
        assert (first.filename, first.compress_type) == ("mimetype", zipfile.ZIP_STORED)
        for name in book.namelist()[1:]:
            ElementTree.fromstring(book.read(name))
        page = book.read("text.xhtml").decode()
    assert "Uno &lt;b&gt; &amp; dos." in page
    assert "<em>Tres</em> y <strong>cuatro</strong>" in page
    assert page.count("<hr/>") == 2


def test_the_reader_of_a_work_knows_its_place(work, monkeypatch, capsys):
    monkeypatch.chdir(work)
    write_scenes(work, SCENES)
    run(capsys, "read", "start")
    assert run(capsys, "read", "next", "r001")[1]["data"]["language"] == \
        "es-ES: a village in Cuenca, today"


def test_prose_is_not_checked_without_a_language(work, monkeypatch, capsys):
    monkeypatch.chdir(work)
    write_scenes(work, SCENES)
    assert run(capsys, "check", "prose")[0] == 0
    write_json(work / "work.json", {**valid_brief(), "language": None})
    assert "brief comes first" in run(capsys, "check", "prose")[1]["summary"]
    assert run(capsys, "check", "soul")[0] == 1


def test_a_book_in_arabic_goes_from_right_to_left(tmp_path):
    work = {**valid_brief(), "language": "ar-EG"}
    [_, epub] = build(tmp_path, work, {"01-a": "قالت: صباح الخير"})
    with zipfile.ZipFile(tmp_path / epub) as book:
        assert b'dir="rtl"' in book.read("text.xhtml")
        assert b'page-progression-direction="rtl"' in book.read("book.opf")


def test_a_draft_export_says_so(work, monkeypatch, capsys):
    monkeypatch.chdir(work)
    assert "at least one scene" in run(capsys, "export", "--draft")[1]["summary"]
    write_scenes(work, SCENES)
    assert run(capsys, "export")[0] == 1
    code, answer = run(capsys, "export", "--draft")
    assert code == 0 and "draft" in answer["warnings"][0]
