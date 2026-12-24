from conftest import valid_brief, valid_outline, valid_soul

from micerv.cli import BLANK_WORK
from micerv.design import check_brief, check_outline, check_soul


def test_the_valid_design_passes():
    assert check_brief(valid_brief()) == []
    assert check_soul(valid_soul()) == []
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
    assert check_soul(soul) == ["soul decision 'ending': the choice is on its own obvious list"]


def test_four_obvious_options_are_not_enough():
    soul = valid_soul()
    soul["decisions"][0] = {**soul["decisions"][0], "obvious": ["a", "b", "c", "d", "D"]}
    assert "5 most obvious" in check_soul(soul)[0]


def test_hostile_shapes_are_problems_not_crashes():
    for junk in (None, 3, "x", [], [1], {"a": 1}):
        assert check_soul({"decisions": junk, "voice": junk, "characters": junk,
                           "allowed_cliches": junk})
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
