import json
from random import Random

import pytest
from conftest import SCENE_1, SCENE_2, SCENES, final_note, first_note, second_note

from micerv.envelope import BadInput
from micerv.reader import report, session
from micerv.work import read_object, text_hash


def read_all(root, *notes, trial=False):
    reading = session.start(root, root / "text", "tester", trial)["id"]
    for note in notes:
        session.add_note(root, reading, note)
    return reading


def problems_of(root, *notes, trial=False):
    return report.problems(session.load(root, read_all(root, *notes, trial=trial)))


def test_a_clean_reading_has_no_problems(text):
    assert problems_of(text, first_note(), second_note(), final_note()) == []


def test_the_reader_sees_one_scene_at_a_time_and_no_plan(text):
    (text / "docs").mkdir()
    (text / "docs/outline.json").write_text('{"secret": "SPOILER"}', encoding="utf-8")
    reading = session.start(text, text / "text", "tester", False)["id"]
    step = session.next_step(text, reading)
    assert step["text"] == SCENE_1
    assert SCENE_2 not in json.dumps(step, ensure_ascii=False)
    assert "SPOILER" not in json.dumps(step)


def test_an_invented_quote_is_refused_and_nothing_is_saved(text):
    reading = read_all(text)
    fact = {"subject": "Marta", "attribute": "dog", "value": "Lobo",
            "quote": "Marta tiene un perro"}
    with pytest.raises(BadInput) as refused:
        session.add_note(text, reading, first_note(facts=[fact]))
    assert "word for word" in refused.value.problems[0]
    assert session.load(text, reading)["notes"] == []


def test_a_scene_not_read_yet_cannot_be_quoted(text):
    ahead = {"what": "x", "scene": "01-the-key", "quote": "Marta tiene doce años",
             "scene_before": "02-the-wardrobe", "quote_before": "cumple trece años"}
    with pytest.raises(BadInput) as refused:
        read_all(text, first_note(contradictions=[ahead]))
    assert "those you have read" in refused.value.problems[0]


def test_a_changed_fact_must_be_judged_even_if_the_reader_missed_it(text):
    reading = read_all(text, first_note(), second_note())
    assert session.next_step(text, reading)["conflicts"][0]["id"] == "c1"
    with pytest.raises(BadInput) as refused:
        session.add_note(text, reading, final_note(conflicts=[]))
    assert refused.value.problems == ["conflict 'c1' has no verdict"]


def test_an_error_between_facts_is_reported_with_both_quotes(text):
    verdict = [{"id": "c1", "verdict": "error", "why": "Her age jumps."}]
    [problem] = problems_of(text, first_note(), second_note(), final_note(conflicts=verdict))
    assert "Marta tiene doce años" in problem and "cumple trece años" in problem


def test_the_same_contradiction_seen_twice_is_reported_once(text):
    seen = {"what": "Her age jumps.", "scene": "02-the-wardrobe",
            "quote": "Marta cumple trece años", "scene_before": "01-the-key",
            "quote_before": "Marta tiene doce años"}
    verdict = [{"id": "c1", "verdict": "error", "why": "Her age jumps."}]
    assert len(problems_of(text, first_note(), second_note(contradictions=[seen]),
                           final_note(conflicts=verdict))) == 1


def test_a_forgotten_question_is_reported(text):
    verdict = [{"id": "door", "verdict": "forgotten", "why": "Never opened."}]
    [problem] = problems_of(text, first_note(), second_note(closes=[]),
                            final_note(open_questions=verdict))
    assert "forgets the question" in problem


def test_boredom_and_an_unearned_ending_are_reported(text):
    ending = {"earned": False, "why": "Out of nowhere.", "quote": "dentro solo hay otra llave"}
    found = problems_of(text, first_note(opens=[]), second_note(closes=[], keep_reading=False),
                        final_note(ending=ending))
    assert len(found) == 3


def test_a_trial_reads_only_the_first_scene(text):
    final = final_note(conflicts=[])
    assert problems_of(text, first_note(), final, trial=True) == []
    assert problems_of(text, first_note(opens=[]), final, trial=True)


def test_the_text_cannot_change_under_a_reading(text):
    reading = read_all(text, first_note())
    (text / "text/01-the-key.md").write_text("Otra cosa.", encoding="utf-8")
    with pytest.raises(BadInput, match="changed"):
        session.next_step(text, reading)


def test_clean_readings_must_outnumber_the_others(text):
    bad = (first_note(), second_note(keep_reading=False), final_note())
    good = (first_note(), second_note(), final_note())
    assert report.verdict_problems(text, text_hash(SCENES), False)
    read_all(text, *bad)
    read_all(text, *good)
    assert report.verdict_problems(text, text_hash(SCENES), False)
    read_all(text, *good)
    assert report.verdict_problems(text, text_hash(SCENES), False) == []
    assert report.verdict_problems(text, "another text", False)


def test_a_reading_of_another_folder_proves_nothing_about_the_work(text):
    (text / "other").mkdir()
    for name, content in SCENES.items():
        (text / f"other/{name}.md").write_text(content, encoding="utf-8")
    reading = session.start(text, text / "other", "tester", False)["id"]
    for note in (first_note(), second_note(), final_note()):
        session.add_note(text, reading, note)
    assert report.verdict_problems(text, text_hash(SCENES), False)


def test_flat_tension():
    def notes(*scores):
        return [{"scene": str(i), "tension": s} for i, s in enumerate(scores, 1)]
    assert report.flat_stretches(notes(30, 35, 39)) == ["3"]
    assert report.flat_stretches(notes(30, 35, 40)) == []
    assert report.flat_stretches(notes(80, 82, 81)) == []


@pytest.mark.parametrize("junk", [{}, {"scene": 3}, first_note(facts=None),
                                  first_note(facts=[None]), first_note(opens=[{}]),
                                  first_note(closes=[{"id": ["x"]}]), first_note(tension="9"),
                                  first_note(tension=101), first_note(keep_reading="yes"),
                                  first_note(weakest=None), first_note(contradictions=[{}])])
def test_hostile_notes_are_refused(text, junk):
    reading = read_all(text)
    with pytest.raises(BadInput):
        session.add_note(text, reading, junk)


@pytest.mark.parametrize("junk", [{}, final_note(conflicts=[{"id": ["c1"]}]),
                                  final_note(ending=[]), final_note(open_questions=[{"id": {}}])])
def test_hostile_final_notes_are_refused(text, junk):
    reading = read_all(text, first_note(), second_note())
    with pytest.raises(BadInput):
        session.add_note(text, reading, junk)


@pytest.mark.parametrize("name", ["../../work", "r1", "r0001/../r001", "", "r999"])
def test_a_reading_id_cannot_leave_its_folder(text, name):
    with pytest.raises(BadInput):
        session.load(text, name)


def test_a_cut_while_saving_keeps_the_previous_note(text, monkeypatch):
    reading = read_all(text, first_note())

    def cut(*_):
        raise OSError("power cut")
    monkeypatch.setattr("micerv.work.os.replace", cut)
    with pytest.raises(OSError):
        session.add_note(text, reading, second_note())
    assert len(read_object(text / f".micerv/readings/{reading}.json")["notes"]) == 1


JUNK = [None, True, -1, 1e308, "", "x" * 50, [], {}, [None], {"id": []}]


def damaged(value, random):
    """A copy of an object or a list with one part of it, at any depth, removed or made junk."""
    copy = value.copy()
    key = random.choice(list(copy) if isinstance(copy, dict) else range(len(copy)))
    if random.random() < 0.2:
        del copy[key]
    elif isinstance(copy[key], (dict, list)) and copy[key] and random.random() < 0.7:
        copy[key] = damaged(copy[key], random)
    else:
        copy[key] = random.choice(JUNK)
    return copy


def test_random_damage_to_a_note_never_crashes(text):
    """Every damaged note is saved or refused with its reason; no other exception gets out."""
    random = Random(20261224)
    outcomes = {"saved": 0, "refused": 0}
    for position in range(3):
        for _ in range(150):
            reading = read_all(text)
            notes = [first_note(), second_note(), final_note()]
            for note in notes[:position]:
                session.add_note(text, reading, note)
            try:
                session.add_note(text, reading, damaged(notes[position], random))
                outcomes["saved"] += 1
            except BadInput:
                outcomes["refused"] += 1
            if (saved := session.load(text, reading))["final"] is not None:
                report.problems(saved)
    assert min(outcomes.values()) > 0
