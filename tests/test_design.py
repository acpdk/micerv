import pytest
from conftest import valid_brief, valid_outline, valid_soul

from micerv.cli import BLANK_WORK
from micerv.design import check_brief, check_outline, check_soul


def test_the_valid_design_passes():
    assert check_brief(valid_brief()) == []
    assert check_soul(valid_soul(), "es-ES") == []
    assert check_outline(valid_outline(), 1000) == []


def test_the_blank_brief_does_not_pass():
    problems = " ".join(check_brief(BLANK_WORK))
    for name in ("title", "audience", "seed", "emotion", "odd_rule"):
        assert name in problems


def test_target_words_limits():
    for words, passes in ((999, False), (1000, True), (15_000, True), (15_001, False),
                          (True, False), ("3000", False)):
        assert (check_brief({**valid_brief(), "target_words": words}) == []) is passes, words


def test_a_choice_on_its_own_obvious_list_fails():
    soul = valid_soul()
    soul["decisions"][2]["chosen"] = "  DOS "
    assert check_soul(soul, "es-ES") == [
        "soul decision 'ending': the choice is on its own obvious list"]


def test_four_obvious_options_are_not_enough():
    soul = valid_soul()
    soul["decisions"][0] = {**soul["decisions"][0], "obvious": ["a", "b", "c", "d", "D"]}
    assert "5 most obvious" in check_soul(soul, "es-ES")[0]


def test_hostile_shapes_are_problems_not_crashes():
    for junk in (None, 3, "x", [], [1], {"a": 1}):
        assert check_soul({"decisions": junk, "voice": junk, "characters": junk,
                           "allowed_cliches": junk, "language": junk}, "es-ES")
        assert check_outline({"scenes": junk, "left_open": junk}, 1000)
        assert check_outline({"scenes": [{"id": junk, "opens": junk, "closes": junk}] * 2}, 1000)
        assert check_brief({"soul": junk, "kind": junk, "mode": junk, "target_words": junk})


def test_a_question_that_never_closes_needs_a_reason():
    outline = valid_outline()
    outline["scenes"][1]["closes"] = []
    assert "never closes" in check_outline(outline, 1000)[0]
    outline["left_open"] = {"door": "The reader decides."}
    assert check_outline(outline, 1000) == []


def test_closing_what_is_not_open_fails():
    outline = valid_outline()
    outline["scenes"][1]["closes"] = ["door", "door"]
    assert check_outline(outline, 1000) == [
        "outline 02-the-wardrobe: closes 'door', which is not open"]


def test_scenes_are_numbered_in_order_and_fit_the_length():
    outline = valid_outline()
    outline["scenes"].reverse()
    assert any("reading order" in p for p in check_outline(outline, 1000))
    assert any("add up" in p for p in check_outline(valid_outline(), 2000))


def changed(data, path, value):
    """A copy with the value at the path replaced."""
    if not path:
        return value
    copy = data.copy()
    copy[path[0]] = changed(copy[path[0]], path[1:], value)
    return copy


@pytest.mark.parametrize(("path", "value", "expected"), [
    (["voice", "rules"], ["one", "two"], "at least 3 rules"),
    (["voice", "tense"], "", "'tense' is empty"),
    (["characters"], [], "'characters' is empty"),
    (["characters"], ["Marta"], "list of objects"),
    (["characters", 0, "habit"], "<habit>", "'habit' is empty"),
    (["decisions", 0, "reason"], "", "'reason' is empty"),
    (["decisions", 0, "id"], "other", "'premise' is missing"),
    (["language"], {}, "'variety' is empty"),
    (["language", "dialogue"], "*", "marks that open speech"),
    (["language", "slang"], [], "'slang' needs 3"),
    (["language", "slang", 0, "who"], "", "'who' is empty"),
    (["language", "foreign"], valid_soul()["language"]["foreign"][:4], "'foreign' needs 5"),
    (["language", "foreign"], valid_soul()["language"]["foreign"][:1] * 5, "'foreign' needs 5"),
    (["language", "foreign", 0, "say"], "x" * 101, "at most 50 phrases"),
    (["language", "foreign", 0, "instead"], "", "'instead' is empty"),
    (["allowed_cliches"], ["held-breath"], "is an object"),
    (["allowed_cliches"], {"no-such-id": "because"}, "known id"),
    (["allowed_cliches"], {"held-breath": ""}, "known id"),
])
def test_each_part_of_the_soul_is_checked(path, value, expected):
    assert expected in " ".join(check_soul(changed(valid_soul(), path, value), "es-ES"))


@pytest.mark.parametrize(("path", "value", "expected"), [
    (["scenes"], valid_outline()["scenes"][:1], "at least 2"),
    (["scenes", 1], "02-the-wardrobe", "list of objects"),
    (["scenes", 0, "id"], "the key", "look like 01-the-key"),
    (["scenes", 0, "goal"], "", "'goal' is empty"),
    (["scenes", 1, "turn"], "", "'turn' is empty"),
    (["scenes", 0, "words"], 10 ** 400, "whole number"),
    (["scenes", 0, "words"], 0, "whole number"),
    (["scenes", 0, "opens"], [], "opens no question"),
    (["scenes", 0, "opens", 0, "question"], "", "'question' is empty"),
    (["scenes", 1, "opens"], ["who closed it?"], "list of objects"),
    (["scenes", 1, "closes"], "door", "list of question ids"),
])
def test_each_part_of_the_outline_is_checked(path, value, expected):
    assert expected in " ".join(check_outline(changed(valid_outline(), path, value), 1000))


@pytest.mark.parametrize("name", ["kind", "mode"])
def test_the_brief_takes_only_known_choices(name):
    assert check_brief({**valid_brief(), name: "novel"})[0].startswith(f"work.json: '{name}' must")


def test_a_language_without_a_list_brings_a_longer_one():
    assert "needs 10 phrases" in " ".join(check_soul(valid_soul(), "eu"))


def test_the_language_is_any_tag_and_says_its_place_when_it_matters():
    for tag in ("es-MX", "es-419", "quz", "zh-Hant-TW", "ca-valencia", "it", "yue-HK",
                "sr-Latn-RS"):
        assert check_brief({**valid_brief(), "language": tag}) == [], tag
    for tag in ("es", "pt", "Spanish", "ES", "", None, 3, "es_MX", "../en", 'en-US"', "spa-MX"):
        assert "'language'" in check_brief({**valid_brief(), "language": tag})[0], tag
