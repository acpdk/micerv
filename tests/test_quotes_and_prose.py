import unicodedata

from micerv.prose import cliche_problems, habit_warnings
from micerv.quotes import find, overlap


def test_a_quote_is_found_across_typography():
    assert find("dijo «ven aquí» - y calló", "Ella dijo “ven\naquí” — y calló.")
    assert find("no está en el texto", "Ella dijo que sí.") is None


def test_a_short_or_wrong_quote_never_counts():
    for quote in ("a", "Ella dijo", "", None, 7, ["Ella dijo que sí"]):
        assert find(quote, "Ella dijo que sí, y Ella dijo que no.") is None


def test_overlap():
    text = "Uno dos tres cuatro cinco seis siete."
    assert overlap("dos tres cuatro", "cuatro cinco seis", text)
    assert not overlap("uno dos tres", "cinco seis siete", text)


def test_cliches_in_both_languages_name_the_line():
    problems = cliche_problems({"01-a": "Hola.\nContuvo el aliento.",
                                "02-b": "Her heart pounded."}, set())
    assert [p.split(":")[0] for p in problems] == ["01-a, line 2", "02-b, line 1"]


def test_typography_does_not_hide_a_cliche():
    nfd = unicodedata.normalize("NFD", "Contuvo la respiración.")
    for text in ("Contuvo la\nrespiración.", nfd, "A breath she didn’t know she held."):
        assert len(cliche_problems({"01-a": text}, set())) == 1, text


def test_a_phrase_repeated_without_end_is_cut():
    assert len(cliche_problems({"01-a": "ethereal " * 500_000}, set())) == 20


def test_an_allowed_cliche_passes():
    assert cliche_problems({"01-a": "Contuvo el aliento."}, {"held-breath"}) == []


def test_habits_need_enough_text_and_are_measured():
    repeated = "No era miedo, era frío como si nada. "
    assert habit_warnings(repeated) == []
    warnings = " ".join(habit_warnings(repeated * 60))
    for habit in ("not X but Y", "as if", "flat rhythm", "appears"):
        assert habit in warnings
