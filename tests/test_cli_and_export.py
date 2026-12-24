import io
import json
import zipfile
from xml.etree import ElementTree

from conftest import SCENES, valid_brief, write_scenes

from micerv.cli import main
from micerv.export import build


def run(capsys, *arguments):
    code = main(list(arguments))
    return code, json.loads(capsys.readouterr().out)


def test_every_answer_is_one_envelope_with_its_exit_code(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run(capsys, "flow", "next")[0] == 2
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
    for raw in ("", "{", "[]", "[" * 100_000):
        monkeypatch.setattr("sys.stdin", io.StringIO(raw))
        assert run(capsys, "read", "note", "r001")[0] == 2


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


def test_a_draft_export_says_so(work, monkeypatch, capsys):
    monkeypatch.chdir(work)
    write_scenes(work, SCENES)
    assert run(capsys, "export")[0] == 1
    code, answer = run(capsys, "export", "--draft")
    assert code == 0 and "draft" in answer["warnings"][0]
