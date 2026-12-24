import json
from concurrent.futures import ThreadPoolExecutor
from random import Random

import pytest
from conftest import (
    SCENE_1,
    SCENE_2,
    SCENES,
    final_note,
    first_note,
    scene_note,
    second_note,
    write_json,
    write_scenes,
)

from micerv.envelope import BadInput
from micerv.reader import report, session
from micerv.work import create_record, read_object, records, text_hash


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
    found = problems_of(text, first_note(opens=[], keep_reading=False), second_note(closes=[]),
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
    bad = (first_note(keep_reading=False), second_note(), final_note())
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


def test_a_reading_id_cannot_name_a_file_that_exists(text):
    write_json(text / "work.json", {"kind": "short-story"})
    session.start(text, text / "text", "tester", False)
    with pytest.raises(BadInput, match="no record"):
        session.load(text, "../../work")


def test_a_reader_who_stops_after_the_last_scene_has_not_stopped(text):
    assert problems_of(text, first_note(), second_note(keep_reading=False), final_note()) == []


def test_whole_numbers_count_as_text_and_unknown_keys_are_dropped(text):
    fact = {"subject": "Marta", "attribute": "age", "value": 12, "quote": "Marta tiene doce años"}
    question = {"id": 1, "question": "What does it open?", "quote": "qué puerta abre esa llave"}
    forgotten = [{"id": 1, "verdict": "forgotten", "why": "Never opened."}]
    reading = read_all(text, first_note(facts=[fact], opens=[question], extra="x" * 9),
                       second_note(closes=[]), final_note(open_questions=forgotten))
    saved = session.load(text, reading)
    assert saved["notes"][0]["facts"][0]["value"] == "12"
    assert "extra" not in saved["notes"][0]
    assert "forgets the question" in report.problems(saved)[0]


@pytest.mark.parametrize("changes", [{"value": "x" * 5_000_001}, {"value": "\ud800"}])
def test_a_note_that_could_not_be_read_back_is_not_saved(text, changes):
    reading = read_all(text)
    fact = {**first_note()["facts"][0], **changes}
    with pytest.raises(BadInput):
        session.add_note(text, reading, first_note(facts=[fact]))
    assert session.load(text, reading)["notes"] == []


def test_a_list_has_a_limit(text):
    reading = read_all(text)
    with pytest.raises(BadInput) as refused:
        session.add_note(text, reading, first_note(facts=first_note()["facts"] * 201))
    assert "at most 200" in refused.value.problems[0]


def test_records_saved_at_once_keep_every_one(tmp_path):
    with ThreadPoolExecutor(16) as pool:
        ids = list(pool.map(lambda n: create_record(tmp_path, "v", {"n": n}), range(80)))
    assert len(set(ids)) == 80
    assert {r["n"] for r in records(tmp_path)} == set(range(80))
    assert not list(tmp_path.glob("*.claim")) + list(tmp_path.glob(".*"))


def test_a_trial_that_fails_reports_the_text_as_it_is_now(text):
    read_all(text, first_note(opens=[]), final_note(conflicts=[]), trial=True)
    assert "ask nothing" in report.verdict_problems(
        text, text_hash({"01-the-key": SCENE_1}), True)[0]
    assert "no fresh reader" in report.verdict_problems(text, "the scene, rewritten", True)[0]


BAD_QUOTE = "esto no está escrito"
AGE_JUMPS = {"what": "Her age jumps.", "scene": "02-the-wardrobe", "quote": "cumple trece años",
             "scene_before": "01-the-key", "quote_before": "Marta tiene doce años"}


@pytest.mark.parametrize(("position", "changes", "expected"), [
    (0, {"opens": [{"id": "q", "question": "Why?", "quote": BAD_QUOTE}]}, "'q': the quote"),
    (0, {"opens": first_note()["opens"] * 2}, "give it a new id"),
    (0, {"opens": [{"id": "", "question": "Why?", "quote": "una llave de cobre"}]}, "a new id"),
    (0, {"opens": [{"id": "q", "question": "", "quote": "una llave de cobre"}]}, "is empty"),
    (0, {"weakest": {"quote": SCENE_1[:30], "why": ""}}, "'weakest' needs"),
    (1, {"opens": first_note()["opens"]}, "give it a new id"),
    (1, {"contradictions": [{**AGE_JUMPS, "what": ""}]}, "'what' is empty"),
    (1, {"contradictions": [{**AGE_JUMPS, "quote": BAD_QUOTE}]}, "contradiction 1: the quote"),
    (1, {"closes": [{"id": "door", "quote": BAD_QUOTE}]}, "closes 'door': the quote"),
    (1, {"closes": [{"id": "window", "quote": "abre el armario"}]}, "not an open question"),
    (1, {"contradictions": [{"what": "x", "scene": "02-the-wardrobe", "quote": "cumple trece años",
                             "scene_before": "01-the-key", "quote_before": BAD_QUOTE}]},
     "the earlier side"),
    (2, {"conflicts": [{"id": "c1", "verdict": "maybe", "why": "x"}]}, "'verdict' is one of"),
    (2, {"conflicts": final_note()["conflicts"] * 2}, "one verdict each"),
    (2, {"conflicts": [{"id": "c1", "verdict": "change", "why": ""}]}, "'verdict' is one of"),
    (2, {"conflicts": [*final_note()["conflicts"], {"id": "c9", "verdict": "same", "why": "x"}]},
     "'c9' does not exist"),
    (2, {"contradictions": [{**AGE_JUMPS, "quote": BAD_QUOTE}]}, "contradiction 1: the quote"),
    (2, {"ending": {"earned": True, "why": "", "quote": "dentro solo hay otra"}}, "'ending' needs"),
    (2, {"ending": {"earned": True, "why": "x", "quote": BAD_QUOTE}}, "ending: the quote"),
])
def test_each_part_of_a_note_is_checked(text, position, changes, expected):
    makers = (first_note, second_note, final_note)
    reading = read_all(text, *(make() for make in makers[:position]))
    with pytest.raises(BadInput) as refused:
        session.add_note(text, reading, makers[position](**changes))
    assert expected in " ".join(refused.value.problems)


def test_two_contradictions_of_the_same_scenes_are_both_reported(text):
    other = {**AGE_JUMPS, "what": "Another key.", "quote": "dentro solo hay otra llave",
             "quote_before": "una llave de cobre"}
    assert len(problems_of(text, first_note(), second_note(contradictions=[AGE_JUMPS, other]),
                           final_note())) == 2


def test_only_finished_readings_of_the_same_kind_count(text):
    read_all(text, first_note(), second_note())
    read_all(text, first_note(), final_note(conflicts=[]), trial=True)
    assert "no fresh reader" in report.verdict_problems(text, text_hash(SCENES), False)[0]
    with pytest.raises(BadInput, match="not finished"):
        problems_of(text, first_note())


def test_what_nobody_there_would_say_is_a_problem_with_its_quote(text):
    passage = {"quote": "una llave de cobre", "why": "Copied from English.", "native": "la llave"}
    [problem] = problems_of(text, first_note(foreign=[passage]), second_note(), final_note())
    assert "una llave de cobre" in problem and "There: la llave" in problem
    for changes in ({"quote": BAD_QUOTE}, {"native": ""}, {"why": None}):
        with pytest.raises(BadInput):
            read_all(text, first_note(foreign=[{**passage, **changes}]))


def test_the_reader_is_told_the_language_and_its_place(text):
    reading = session.start(text, text / "text", "tester", False, "es-MX")["id"]
    assert session.next_step(text, reading)["language"] == "es-MX"
    with pytest.raises(BadInput, match="tag"):
        session.start(text, text / "text", "tester", False, "Spanish")


def test_a_finished_reading_takes_no_more_notes(text):
    reading = read_all(text, first_note(), second_note(), final_note())
    with pytest.raises(BadInput, match="finished"):
        session.add_note(text, reading, final_note())


def test_a_contradiction_seen_at_the_end_and_a_flat_stretch_are_reported(tmp_path):
    scenes = {f"0{n}-day": f"El día {n} llovió sobre el puerto y nadie salió." for n in (1, 2, 3)}
    write_scenes(tmp_path, scenes)
    seen = {"what": "It rained twice.", "scene": "03-day", "quote": "El día 3 llovió",
            "scene_before": "01-day", "quote_before": "El día 1 llovió"}
    question = {"id": "q", "question": "Who?", "quote": "nadie salió" + "."}
    notes = [scene_note(i, t, tension=20, opens=[question] if i == "01-day" else [])
             for i, t in scenes.items()]
    found = problems_of(tmp_path, *notes, {
        "conflicts": [], "contradictions": [seen],
        "open_questions": [{"id": "q", "verdict": "deliberate", "why": "x"}],
        "ending": {"earned": True, "why": "x", "quote": "El día 3 llovió"}})
    assert "It rained twice." in found[0] and "flat" in found[1]


def test_a_text_with_too_many_scenes_is_refused(tmp_path):
    write_scenes(tmp_path, {f"{n:03d}-day": "Nada." for n in range(1, 202)})
    with pytest.raises(BadInput, match="at most 200"):
        session.start(tmp_path, tmp_path / "text", "tester", False)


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
