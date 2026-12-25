"""The sentence-by-sentence check of an article."""

import json
import time

import pytest
from article_work import SECTIONS, answers, checks, claim, dossier, library, write_article
from conftest import write_json, write_scenes

from micerv.article import sentences, sources, verify
from micerv.flow import stages


@pytest.fixture
def article(tmp_path):
    return write_article(tmp_path)


def problems(root, text, *given):
    return verify.note_problems(answers("x", *given), "x", text, library(root))


COUNT = "En 2021 quedaban 14.824 cabinas en España"


@pytest.mark.parametrize("text, cut", [
    ("Quedaban 14.824 cabinas. ¿Seguro? Sí, el 3.5 % más.",
     ["Quedaban 14.824 cabinas.", "¿Seguro?", "Sí, el 3.5 % más."]),
    ("Es falso. Ya no.\nNo", ["Es falso.", "Ya no.", "No"]),
    ("El Sr. Pérez y la Sra. Díaz citan el art. 5. Bien.",
     ["El Sr. Pérez y la Sra. Díaz citan el art. 5.", "Bien."]),
    ("La red. J. Smith no.", ["La red.", "J. Smith no."]),
    ("Dijo «basta». Y salió... corriendo. (Fin.) Ya.",
     ["Dijo «basta».", "Y salió...", "corriendo.", "(Fin.)", "Ya."]),
    ("電話は消えた。誰が決めた？国会だ。", ["電話は消えた。", "誰が決めた？", "国会だ。"]),
    ("फ़ोन बूथ हट गए। किसने तय किया?", ["फ़ोन बूथ हट गए।", "किसने तय किया?"]),
    ("من قرر ذلك؟ البرلمان.", ["من قرر ذلك؟", "البرلمان."]),
    ("یہ ختم ہوا۔ کس نے کہا؟", ["یہ ختم ہوا۔", "کس نے کہا؟"]), (" ... — ", [])])
def test_a_text_is_cut_into_sentences(text, cut):
    assert [s.text for s in sentences.split(text)] == cut


def _seconds_to_cut(text):
    started = time.process_time()
    sentences.split(sentences.plain(text))
    sentences.numbers(text)
    sentences.speeches(text)
    return time.process_time() - started


@pytest.mark.parametrize("unit", [".", "[", "[a](", "1.", "«", "\"a", "[a](("])
def test_the_time_to_cut_a_hostile_text_grows_no_faster_than_the_text(unit):
    # Four times the text: about 4 times the time, or 16 if it goes back over what it read.
    # A limit in seconds would measure the machine.
    short, long = (_seconds_to_cut((unit * size)[:size] + "a") for size in (10_000, 40_000))
    assert long < max(0.5, 8 * short)


def test_a_link_starts_at_its_last_bracket():
    assert sentences.plain("[sic [la orden](https://a.example/b)") == "[sic la orden"


@pytest.mark.parametrize("text, values", [
    ("en 1984 200 personas", {"1984", "200"}), ("1.234,5 y 1,234.5", {"1234.5"}),
    ("un 1,5 % y 15", {"1.5", "15"}), ("3,50 euros", {"3.5"}), ("12 345 678", {"12345678"}),
    ("14.824 o 14’824", {"14824"}), ("1,00,000 rupias", {"100000"}),
    ("٣٤٥ و ١٬٢٣٤", {"345", "1234"}),
    ("COVID-19, G7 y mp3", set()), ("2010-2020", {"2010", "2020"}), ("007", {"7"}),
    ("2025年", {"2025"}), ("el 23.10.2026 y 12/09/2018", {"23", "10", "2026", "12", "9", "2018"})])
def test_a_number_is_one_value_however_it_is_written(text, values):
    assert sentences.numbers(text) == values


def test_the_marks_of_markdown_are_not_text():
    text = "## Lista\n\n1. **Uno**\n2) dos\n- [tres](https://x.org/a_(b)) fin"
    assert sentences.plain(text) == "Lista\n\nUno\ndos\ntres fin"


@pytest.mark.parametrize("ns", [[1, 2], [1, 3, 2], [1, 2, 2], [1, 2, 3, 4], ["1", 2, 3]])
def test_no_sentence_is_skipped(article, ns):
    given = [{"n": n, "claims": [], "not_a_claim": "x"} for n in ns]
    found = verify.note_problems({"part": "x", "sentences": given}, "x", "Sí. No. Ya.",
                                 library(article))
    assert "the 3 sentences, each one once and in order" in found[0]


def test_a_sentence_without_claims_says_why(article):
    assert problems(article, "Da pena.", "an opinion") == []
    for empty in ("", " "):
        assert "'not_a_claim' does not say why" in problems(article, "Da pena.", empty)[0]


@pytest.mark.parametrize("change, problem", [
    ({"evidence": [{"source": "s003", "quote": "Todos los vecinos de Cuenca"}]}, "not in s003"),
    ({"evidence": [{"source": "s003", "quote": "Cuenca"}]}, "fewer than 12"),
    ({"evidence": [{"source": "s003", "quote": 3}]}, "not in s003"),
    ({"evidence": []}, "with at least one"), ({"verdict": "true"}, "'verdict' is one of"),
    ({"verdict": "false"}, "'false' needs 'why'"), ({"verdict": "beyond"}, "needs 'why'"),
    ({"verdict": "unsupported"}, "needs 'why'"), ({"says": ""}, "'says' is empty")])
def test_a_claim_without_its_evidence_is_refused(article, change, problem):
    good = claim("some asked", "s003", "Algunos vecinos de Cuenca pidieron conservar la cabina")
    text = "Algunos vecinos de Cuenca pidieron conservar la suya."
    assert problems(article, text, [good]) == []
    found = problems(article, text, [{**good, **change}])
    assert problem in found[0] and found[0].startswith("sentence 1, claim 1")


def test_a_claim_with_no_source_needs_only_the_reason(article):
    wrong = {"says": "x", "verdict": "unsupported", "why": "Nobody says it.", "evidence": []}
    assert problems(article, "Quedaban 99 cabinas.", [wrong]) == []


@pytest.mark.parametrize("text, holds", [
    ("Quedaban 14,824 cabinas en España.", True), ("Quedaban 14 824 cabinas en España.", True),
    ("Quedaban 14.284 cabinas en España.", False), ("En 2022 quedaban 14.824 cabinas.", False),
    ("Quedaban casi 15.000 cabinas en España.", False), ("Quedaban 148,24 cabinas.", False)])
def test_a_number_is_in_the_quote_or_is_explained(article, text, holds):
    found = problems(article, text, [claim("x", "s001", COUNT)])
    assert (found == []) is holds
    assert holds or "the evidence does not hold" in found[0]
    assert problems(article, text, [claim("x", "s001", COUNT, sum="rounded")]) == []


def test_a_number_cannot_hide_among_the_opinions(article):
    assert "it holds a number" in problems(article, "Quedaban 14.824 cabinas.", "known")[0]
    assert problems(article, "¿Quién marcó un número en 2021?", "a question") == []


@pytest.mark.parametrize("said, holds", [
    ("«Nadie las usaba ya», contó.", True), ("“Nadie las usaba ya”, contó.", True),
    ("«Nadie las quería ya», contó.", False), ("“Nadie las quería ya”, contó.", False),
    ("„Nadie las quería ya“, contó.", False), ("\"Nadie las quería ya\", contó.", False),
    ("‘Nadie las quería ya’, contó.", False), ("「だれも使っていなかった」と言った。", False),
    ("『だれも使っていなかった』と言った。", False), ("La «cabina de la plaza», contó.", False),
    ("La «cabina de plaza», contó.", True)])
def test_words_in_quotation_marks_are_the_ones_said(article, said, holds):
    good = claim("x", "s002", "«Nadie las usaba ya», contó")
    found = problems(article, said, [good])
    assert (found == []) is holds
    assert holds or "in quotation marks" in found[0]
    assert problems(article, said, [{**good, "translated": "English"}]) == []


def test_invented_words_pass_neither_as_an_opinion_nor_joined_nor_with_a_sum(article):
    text = "«Nadie las usaba ya en España»."
    joined = [claim("x", "s002", "«Nadie las usaba ya»"),
              claim("y", "s001", "14.824 cabinas en España")]
    for answer in ("an opinion", joined, [{**joined[0], "sum": "."}]):
        assert "in quotation marks" in problems(article, text, answer)[0]


def test_words_said_in_two_sentences_are_both_looked_up(article):
    text = "«Nadie las usaba ya. Eran un robo», contó."
    good = claim("x", "s002", "«Nadie las usaba ya», contó la portavoz")
    assert ["sentence 2" in p for p in problems(article, text, [good], [good])] == [True]


def test_a_date_is_a_quote_although_it_is_short(article):
    card = sources.save(article, "", "x", "Riga, 23.10.2026. Acta 40.", sources.EXCERPT)
    text = "Fue el 23 de octubre de 2026."
    assert problems(article, text, [claim("x", card["id"], "23.10.2026")]) == []
    for short in ("Acta 40.", "0.2026"):
        assert short in problems(article, "Hay acta.", [claim("x", card["id"], short)])[0]


def test_the_marks_of_bold_in_a_source_do_not_hide_a_quote(article):
    card = sources.save(article, "", "x", "Quedaban **pocas** cabinas en Teruel", sources.EXCERPT)
    good = claim("x", card["id"], "Quedaban pocas cabinas")
    assert problems(article, "Quedaban pocas.", [good]) == []


def test_what_the_person_lived_is_a_source_and_a_warning(article):
    text = "Yo llamaba a mi madre desde la cabina."
    raw = answers("x", [claim("they called", "author", "Yo llamaba a mi madre")])
    assert verify.add_note(article, "x", text, raw, library(article)) == []
    notes = verify.load(article, {"x": text}, library(article))
    assert "only the person's own word" in verify.warnings(notes, dossier())[0]


def test_a_note_belongs_to_the_exact_words(article):
    raw = answers("x", [claim("count", "s001", COUNT)])
    verify.add_note(article, "x", "Quedaban 14.824 cabinas.", raw, library(article))
    for text, stands in (("Quedaban 14.824 cabinas.", True), ("Había 14.824 cabinas.", False)):
        assert bool(verify.load(article, {"x": text}, library(article))["x"]) is stands


def test_a_damaged_note_does_not_count(article):
    write_scenes(article, SECTIONS)
    part, text = "02-the-square", sentences.plain(SECTIONS["02-the-square"])
    verify.add_note(article, part, text, checks()[part], library(article))
    path = article / f".micerv/checks/{part}.json"
    good = json.loads(path.read_text("utf-8"))
    evidence = good["note"]["sentences"][0]["claims"][0]["evidence"][0]
    evidence["quote"] = "lo que nadie dijo nunca"
    for damaged in (good, {**good, "note": 3}, {**good, "note": {"part": part, "sentences": 3}}):
        write_json(path, damaged)
        _, found = stages.evaluate(stages.load(article))
        assert any(p.startswith(f"{part}: nobody") for p in found)
