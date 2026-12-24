import unicodedata

import pytest

from micerv.language import cliche_ids, count_words, is_right_to_left, known_languages, pack
from micerv.prose import phrase_problems, warnings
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
    [spanish] = phrase_problems({"01-a": "Hola.\nContuvo el aliento."}, "es-MX", {})
    [english] = phrase_problems({"02-b": "Her heart pounded."}, "en-GB", {})
    assert spanish.startswith("01-a, line 2") and english.startswith("02-b, line 1")
    assert phrase_problems({"02-b": "Her heart pounded."}, "es-MX", {}) == []


def test_typography_does_not_hide_a_cliche():
    nfd = unicodedata.normalize("NFD", "Contuvo la respiración.")
    for tag, text in (("es-ES", "Contuvo la\nrespiración."), ("es-ES", nfd),
                      ("en-US", "A breath she didn’t know she held.")):
        assert len(phrase_problems({"01-a": text}, tag, {})) == 1, text


def test_a_phrase_repeated_without_end_is_cut():
    assert len(phrase_problems({"01-a": "ethereal " * 500_000}, "en-US", {})) == 20


def test_an_allowed_cliche_passes():
    assert phrase_problems({"01-a": "Contuvo el aliento."}, "es-ES",
                           {"allowed_cliches": {"held-breath": "x"}}) == []


def test_habits_need_enough_text_and_are_measured():
    repeated = "No era miedo, era frío como si nada. "
    assert warnings({"01-a": repeated}, "es-ES", {}) == []
    found = " ".join(warnings({"01-a": repeated * 60}, "es-ES", {}))
    for habit in ("not X but Y", "as if", "flat rhythm", "appears"):
        assert habit in found


def test_every_list_compiles_and_answers_for_the_same_phrases():
    assert set(known_languages()) >= {"es", "en", "pt", "fr", "it", "de"}
    for name in known_languages():
        assert {p.id for p in pack(name).cliches} == cliche_ids(), name


@pytest.mark.parametrize(("tag", "text"), [
    ("fr-FR", "Il retint son souffle."), ("it", "Trattenne il fiato."),
    ("pt-BR", "Ela conteve a respiração."), ("de-DE", "Er hielt den Atem an.")])
def test_the_same_cliche_in_other_languages(tag, text):
    assert "(held-breath)" in phrase_problems({"01-a": text}, tag, {})[0]


@pytest.mark.parametrize(("tag", "text", "expected"), [
    ("es-MX", "¿Queréis agua?", "queréis"), ("es-ES", "Órale, güey.", "órale"),
    ("es-CL", "Vosotros sabréis.", "vosotros"), ("en-US", "The colour of it.", "colour"),
    ("pt-PT", "Perdeu o ônibus.", "ônibus"), ("de-CH", "Auf der Straße.", "straße")])
def test_words_of_another_place_are_a_warning(tag, text, expected):
    [found] = warnings({"01-a": text}, tag, {})
    assert "another place" in found and expected in found


def test_words_of_the_place_itself_are_not():
    assert warnings({"01-a": "¿Queréis zumo?"}, "es-ES", {}) == []
    assert warnings({"01-a": "¿Vos sos de acá, pibe?"}, "es-AR", {}) == []


def test_a_phrase_copied_from_english_is_a_warning():
    assert "puso los ojos en blanco" in warnings({"01-a": "Rodó los ojos."}, "es-ES", {})[0]


def test_what_the_work_calls_foreign_is_vetoed_in_any_script():
    soul = {"language": {"foreign": [{"say": "sentido común", "instead": "a"},
                                     {"say": "做出决定", "instead": "决定"}]}}
    assert len(phrase_problems({"01-a": "Sentido\nComún. Consentido común."}, "eu", soul)) == 1
    assert "决定" in phrase_problems({"01-a": "他终于做出决定了。"}, "zh-CN", soul)[0]
    assert "no list" in warnings({"01-a": "Kaixo."}, "eu", soul)[0]


def test_speech_marked_as_in_another_language_is_a_warning():
    scenes = {"01-a": "—Hola.\n“Adiós.”\n—¿Ya?"}
    [found] = warnings(scenes, "es-ES", {"language": {"dialogue": "—"}})
    assert "1 line(s) open with “" in found
    assert warnings(scenes, "es-ES", {"language": {"dialogue": "—“"}}) == []


@pytest.mark.parametrize(("text", "expected"), [
    ("l'homme qui rit", 3), ("—Hola, tía —dijo.", 3), ("हिन्दी में लिखो", 3), ("مَرْحَبًا يا صديقي", 3),
    ("我喜欢看书", 2), ("ฉันรักภาษาไทย", 3), ("我和你 ok", 3), ("བོད་སྐད་ཡིན", 3), ("人々", 1),
    ("한국어로 써요", 2), ("...", 0)])
def test_words_are_counted_in_every_script(text, expected):
    assert count_words(text) == expected


def test_a_quote_is_shorter_in_dense_scripts():
    assert find("我喜欢看书", "我喜欢看书。") is None
    assert find("我喜欢看旧书", "昨天说过，我喜欢看旧书。")


def test_the_direction_comes_from_the_letters_unless_the_tag_names_the_script():
    assert is_right_to_left("pnb-PK", "«سلام» 12") and is_right_to_left("he", "שלום")
    assert not is_right_to_left("es-ES", "Hola, سلام.")
    assert is_right_to_left("pa-Arab-PK", "") and not is_right_to_left("az-Latn", "سلام")


@pytest.mark.parametrize(("tag", "text"), [
    ("it", "Come sai che è morto? Come sai cucinare tu! I sussurri di mia nonna in chiesa."),
    ("pt-BR", "Como você sabe disso? A escolhida para a vaga foi Ana. Tomou lugar à mesa."),
    ("pt-PT", "A parede celular da planta."), ("fr-CA", "Ça fait du sens."),
    ("fr-FR", "L'élu municipal ouvrit la salle."),
    ("de-DE", "Sie kaufte ätherisches Öl, hielt die Luft an und tauchte. Am Ende des Tages."),
    ("en-US", "This time stop at the light. It was a dark blue car in Tyre."),
    ("en-MY", "The colour of the lorry."), ("es-CL", "Eso me hace sentido."),
    ("es-MX", "Tiene dieciséis años. Colgaron un tapiz de lana."),
    ("es-ES", "¿Venís a cenar? ¿Qué decís? Entendió que la memoria USB estaba rota. Tiro al tiro."),
    ("es-ES", "De los tres melones, el elegido era el más feo.")])
def test_ordinary_sentences_raise_nothing(tag, text):
    assert phrase_problems({"01-a": text}, tag, {}) == []
    assert warnings({"01-a": text}, tag, {}) == []


@pytest.mark.parametrize(("tag", "say", "text"), [
    ("hi-IN", "हम", "हमें घर जाना है।"), ("hi-IN", "कर", "करीम की किताब"), ("ta-IN", "நான", "நானும்")])
def test_a_vowel_sign_does_not_end_a_word(tag, say, text):
    soul = {"language": {"foreign": [{"say": say, "instead": "x"}]}}
    assert phrase_problems({"01-a": text}, tag, soul) == []
    assert len(phrase_problems({"01-a": f"{say} है"}, tag, soul)) == 1


def test_a_hostile_list_of_phrases_is_cut():
    long = {"language": {"foreign": [{"say": "a " * 2000, "instead": "x"}]}}
    assert phrase_problems({"01-a": "a " * 100_000}, "eu", long) == []
    many = {"language": {"foreign": [{"say": f"w{n}", "instead": "x"} for n in range(99)]}}
    assert len(phrase_problems({"01-a": " ".join(f"w{n}" for n in range(99))}, "eu", many)) == 50


def test_an_apostrophe_that_opens_a_word_is_not_speech():
    soul = {"language": {"dialogue": "”"}}
    assert warnings({"01-a": "'s Avonds kwam hij.\n”Hej”, sa hon."}, "it", soul) == []


def test_sentences_end_in_every_script():
    found = warnings({"01-a": "我喜欢看旧书和新书啊。" * 80}, "zh-CN", {})
    assert any("rhythm" in w for w in found)
