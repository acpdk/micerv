import json
import shlex
import sys
from pathlib import Path

import pytest
from conftest import SCENE_1, SCENE_2, SCENES, final_note, first_note, second_note

from micerv.envelope import BadInput
from micerv.reader import calibrate, command, duel, session
from micerv.work import read_object

CALIBRATION = Path(__file__).parents[1] / "evals/calibration"


@pytest.fixture
def versions(tmp_path):
    (tmp_path / "old.md").write_text(SCENE_1, encoding="utf-8")
    (tmp_path / "new.md").write_text(SCENE_2, encoding="utf-8")
    return tmp_path


def vote(better, text):
    return {"better": better, "quote": text[:30], "why": "It pulls."}


def test_the_duel_swaps_the_order_and_hides_the_names(versions):
    duel_id = duel.start(versions, versions / "old.md", versions / "new.md")
    first = duel.next_step(versions, duel_id)
    assert (first["one"], first["two"]) == (SCENE_1, SCENE_2)
    assert "new.md" not in json.dumps(first)
    duel.vote(versions, duel_id, vote("two", SCENE_2))
    second = duel.next_step(versions, duel_id)
    assert (second["one"], second["two"]) == (SCENE_2, SCENE_1)
    duel.vote(versions, duel_id, vote("one", SCENE_2))
    assert duel.result(versions, duel_id)[0]["winner"].endswith("new.md")


def test_a_judge_who_always_says_one_has_no_winner(versions):
    duel_id = duel.start(versions, versions / "old.md", versions / "new.md")
    duel.vote(versions, duel_id, vote("one", SCENE_1))
    duel.vote(versions, duel_id, vote("one", SCENE_2))
    assert duel.result(versions, duel_id)[0]["winner"] is None


def test_a_longer_winner_is_flagged(versions):
    (versions / "new.md").write_text(SCENE_2 * 3, encoding="utf-8")
    duel_id = duel.start(versions, versions / "old.md", versions / "new.md")
    duel.vote(versions, duel_id, vote("two", SCENE_2))
    duel.vote(versions, duel_id, vote("one", SCENE_2))
    assert "longer" in duel.result(versions, duel_id)[1][0]


def test_a_vote_quotes_the_version_it_chose(versions):
    duel_id = duel.start(versions, versions / "old.md", versions / "new.md")
    with pytest.raises(BadInput):
        duel.vote(versions, duel_id, vote("one", SCENE_2))


def finished_reading(root, contradictions):
    reading = session.start(root, root / "text", "tester", False)["id"]
    for note in (first_note(), second_note(contradictions=contradictions), final_note()):
        session.add_note(root, reading, note)
    return session.load(root, reading)


def test_calibration_counts_found_missed_and_invented(text):
    def finding(what, quote):
        return {"what": what, "scene": "02-the-wardrobe", "quote": quote,
                "scene_before": "01-the-key", "quote_before": "una llave de cobre"}
    reading = finished_reading(text, [finding("age", "Marta cumple trece años"),
                                      finding("invented", "dentro solo hay otra llave")])
    key = {"planted": [{"id": "age", "scene": "02-the-wardrobe", "quote": "trece años el lunes"},
                       {"id": "lost", "scene": "01-the-key", "quote": "Nadie sabe qué puerta"}]}
    assert calibrate.score(reading, key, SCENES) == {
        "planted": 2, "found": ["age"], "missed": ["lost"], "false_alarms": ["invented"]}


def test_every_calibration_key_quotes_its_planted_text_and_not_the_clean_one():
    keys = list(CALIBRATION.glob("*/key.json"))
    assert keys
    for path in keys:
        planted = read_object(path)["planted"]
        assert len({p["id"] for p in planted}) == len(planted)
        for item in planted:
            scene = f"{item['scene']}.md"
            broken = (path.parent / "planted" / scene).read_text(encoding="utf-8")
            clean = (path.parent / "clean" / scene).read_text(encoding="utf-8")
            assert item["quote"] in broken and item["quote"] not in clean


def python(code: str) -> str:
    return shlex.join([sys.executable, "-c", code]) if sys.platform != "win32" \
        else f'{sys.executable} -c {code.replace(" ", chr(9))}'


@pytest.mark.skipif(sys.platform == "win32", reason="the quoting of the test, not of the code")
def test_the_command_gets_the_step_and_a_correction(tmp_path):
    script = ("import sys; p = sys.stdin.read(); "
              "print('Sure:', '{\"ok\": true}' if 'Was refused' in p else 'no json')")
    saved = []
    command.answer_step(python(script), {"text": "ñ"}, saved.append)
    assert saved == [{"ok": True}]


@pytest.mark.skipif(sys.platform == "win32", reason="the quoting of the test, not of the code")
def test_a_command_that_fails_or_never_answers_well_stops():
    for script in ("import sys; sys.exit(3)", "print('no')"):
        with pytest.raises(BadInput):
            command.answer_step(python(script), {}, lambda _: None)
    for missing in ("", "no-such-program-here"):
        with pytest.raises(BadInput):
            command.ask(missing, "x")
