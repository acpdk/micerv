"""Check what must exist before prose: the brief, the soul and the outline."""

from __future__ import annotations

from micerv.language import cliche_ids, pack, tag_problem
from micerv.prose import DIALOGUE_MARKS, MAX_OWN_PHRASE_CHARS, MAX_OWN_PHRASES, NO_MARKS
from micerv.quotes import normalise
from micerv.work import SCENE_ID

STORY = "short-story"
ARTICLE_KINDS = ("blog-post", "press-article")
KIND_WORDS = {STORY: (1_000, 15_000), "blog-post": (400, 4_000), "press-article": (250, 3_000)}
MODES = ("one-shot", "guided")
SOUL_DECISIONS = ("premise", "narrator", "ending", "title")
OBVIOUS_OPTIONS = 5
VOICE_RULES = 3
LANGUAGE_FIELDS = ("variety", "address", "telling")
MIN_SLANG = 3
MIN_FOREIGN, MIN_FOREIGN_WITHOUT_PACK = 5, 10
CHARACTER_FIELDS = ("name", "want", "habit", "avoids", "voice")
TOTAL_WORDS_TOLERANCE = 0.2
HEADLINE = "headline"  # the part of an article that is not a section


def is_filled(value: object) -> bool:
    """Text the author wrote: not empty and not a `<what to write here>` template mark."""
    return isinstance(value, str) and bool(value.strip()) and not value.strip().startswith("<")


def is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def objects(value: object) -> list[dict]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def list_problems(item: dict, names: tuple[str, ...], where: str = "") -> list[str]:
    """`objects` drops what is not an object; this says so instead of losing it in silence."""
    return [f"{where}'{name}' must be a list of objects (empty when there are none)"
            for name in names
            if not isinstance(item.get(name), list) or len(objects(item[name])) != len(item[name])]


def mapping(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def missing_fields(item: dict, fields: tuple[str, ...], where: str) -> list[str]:
    return [f"{where}: '{name}' is empty" for name in fields if not is_filled(item.get(name))]


def headline(brief: dict) -> str:
    """What catches the reader of an article: the title and the line under it."""
    standfirst = mapping(brief.get("article")).get("standfirst")
    return "\n\n".join(t for t in (brief.get("title"), standfirst) if is_filled(t))


def check_brief(work: dict) -> list[str]:
    problems = missing_fields(work, ("title", "audience"), "work.json")
    problems += _article_brief_problems(work) if work.get("kind") in ARTICLE_KINDS else \
        missing_fields(mapping(work.get("soul")), ("seed", "emotion", "odd_rule"),
                       "work.json soul")
    for name, allowed in (("kind", tuple(KIND_WORDS)), ("mode", MODES)):
        if work.get(name) not in allowed:
            problems.append(f"work.json: '{name}' must be one of {', '.join(allowed)}")
    if problem := tag_problem(work.get("language")):
        problems.append(f"work.json: {problem}")
    low, high = KIND_WORDS.get(str(work.get("kind")), KIND_WORDS[STORY])
    words = work.get("target_words")
    if not is_whole(words) or not low <= words <= high:
        problems.append(f"work.json: 'target_words' must be a whole number, {low} to {high}")
    return problems


def _article_brief_problems(work: dict) -> list[str]:
    article = mapping(work.get("article"))
    problems = missing_fields(article, ("question", "why"), "work.json article")
    if not is_list_of_names(article.get("first_hand")):
        problems.append("work.json article: 'first_hand' is the list of what the person saw, did "
                        "or knows, in their words (empty when there is nothing)")
    if "standfirst" in article and not is_filled(article["standfirst"]):
        problems.append("work.json article: 'standfirst' is empty; write it or remove it")
    return problems


def check_soul(soul: dict, language: str) -> list[str]:
    problems = list_problems(soul, ("decisions", "characters"), "soul: ")
    if problems:
        return problems
    problems = decision_problems(objects(soul.get("decisions")), SOUL_DECISIONS, "soul")
    problems += _language_problems(mapping(soul.get("language")), language)
    voice = mapping(soul.get("voice"))
    problems += missing_fields(voice, ("narrator", "tense"), "soul voice")
    rules = voice.get("rules")
    if not isinstance(rules, list) or sum(map(is_filled, rules)) < VOICE_RULES:
        problems.append(f"soul voice: 'rules' needs at least {VOICE_RULES} rules")
    characters = objects(soul.get("characters"))
    if not characters:
        problems.append("soul: 'characters' is empty")
    for index, character in enumerate(characters, 1):
        problems += missing_fields(character, CHARACTER_FIELDS, f"soul character {index}")
    return problems + cliche_problems(soul, "soul")


def cliche_problems(data: dict, file: str) -> list[str]:
    known, allowed = cliche_ids(), data.get("allowed_cliches", {})
    if not isinstance(allowed, dict):
        return [f"{file}: 'allowed_cliches' is an object, {{id: reason}}"]
    return [f"{file} allowed_cliches: '{cliche}' needs a known id and a reason"
            for cliche, reason in allowed.items() if cliche not in known or not is_filled(reason)]


def _language_problems(profile: dict, tag: str) -> list[str]:
    """How this place tells and talks, decided before the first sentence."""
    where = "soul language"
    problems = missing_fields(profile, LANGUAGE_FIELDS, where)
    problems += list_problems(profile, ("slang", "foreign"), f"{where}: ")
    marks = profile.get("dialogue")
    if marks != NO_MARKS and not (isinstance(marks, str) and marks and
                                  set(marks) <= set(DIALOGUE_MARKS)):
        problems.append(f"{where}: 'dialogue' holds the marks that open speech ({DIALOGUE_MARKS}) "
                        f"or '{NO_MARKS}'")
    slang = objects(profile.get("slang"))
    for index, item in enumerate(slang, 1):
        problems += missing_fields(item, ("say", "means", "who"), f"{where}, slang {index}")
    if len(slang) < MIN_SLANG:
        problems.append(f"{where}: 'slang' needs {MIN_SLANG} expressions of that place, age and "
                        "class")
    return problems + foreign_problems(profile, tag, where)


def foreign_problems(profile: dict, tag: str, where: str) -> list[str]:
    """The phrases that a translation would use; `prose` vetoes them in the text."""
    problems, foreign = [], objects(profile.get("foreign"))
    for index, item in enumerate(foreign, 1):
        problems += missing_fields(item, ("say", "instead"), f"{where}, foreign {index}")
    if len(foreign) > MAX_OWN_PHRASES or any(len(str(i.get("say"))) > MAX_OWN_PHRASE_CHARS
                                             for i in foreign):
        problems.append(f"{where}: 'foreign' holds at most {MAX_OWN_PHRASES} phrases of at most "
                        f"{MAX_OWN_PHRASE_CHARS} characters")
    needed = MIN_FOREIGN if pack(tag) else MIN_FOREIGN_WITHOUT_PACK
    if len({normalise(str(i.get("say"))) for i in foreign}) < needed:
        problems.append(f"{where}: 'foreign' needs {needed} phrases that a translation would use "
                        "and nobody there says")
    return problems


def decision_problems(decisions: list[dict], required: tuple[str, ...], file: str) -> list[str]:
    """Each choice goes past the options that come to everyone first."""
    by_id = {str(d.get("id")): d for d in decisions}
    problems = [f"{file}: decision '{name}' is missing" for name in required if name not in by_id]
    for name, decision in by_id.items():
        where = f"{file} decision '{name}'"
        problems += missing_fields(decision, ("chosen", "reason"), where)
        listed = decision.get("obvious")
        obvious = {normalise(o) for o in listed if is_filled(o)} if isinstance(listed, list) \
            else set()
        if len(obvious) < OBVIOUS_OPTIONS:
            problems.append(f"{where}: write the {OBVIOUS_OPTIONS} most obvious options first")
        if normalise(str(decision.get("chosen", ""))) in obvious:
            problems.append(f"{where}: the choice is on its own obvious list")
    return problems


def check_outline(outline: dict, target_words: int) -> list[str]:
    problems = list_problems(outline, ("scenes",), "outline: ")
    scenes = objects(outline.get("scenes"))
    for scene in scenes:
        problems += list_problems(scene, ("opens",), f"outline {scene.get('id')}: ")
    if problems:
        return problems
    if len(scenes) < 2:
        return ["outline: 'scenes' needs at least 2 scenes"]
    ids = [str(s.get("id")) for s in scenes]
    problems += id_problems(ids, "outline")
    for scene_id, scene in zip(ids, scenes, strict=True):
        problems += missing_fields(scene, ("goal", "turn"), f"outline {scene_id}")
    problems += length_problems(scenes, target_words, "outline")
    problems += _memory_problems(ids, outline, scenes)
    return problems + _question_problems(ids, scenes, mapping(outline.get("left_open")))


def _memory_problems(ids: list[str], outline: dict, scenes: list[dict]) -> list[str]:
    """Who is in each scene, and what some of them do not know: the memory of the work uses both."""
    problems = [f"outline {scene_id}: 'who' is the list of people and things that matter in it"
                for scene_id, scene in zip(ids, scenes, strict=True)
                if not is_list_of_names(scene.get("who")) or not scene["who"]]
    if "secrets" not in outline:
        return problems
    problems += list_problems(outline, ("secrets",), "outline: ")
    for index, secret in enumerate(objects(outline["secrets"]), 1):
        problems += missing_fields(secret, ("id", "truth"), f"outline secret {index}")
        if not is_list_of_names(secret.get("known_by")):
            problems.append(f"outline secret {index}: 'known_by' is the list of who knows it when "
                            "the story starts")
    return problems


def check_secret_holders(outline: dict, soul: dict) -> list[str]:
    """Another spelling of a name would make the memory say that they do not know it."""
    names = {normalise(str(c.get("name"))) for c in objects(soul.get("characters"))}
    return [f"outline secret '{s['id']}': '{name}' is not the name of a character in the soul"
            for s in objects(outline.get("secrets")) for name in s["known_by"]
            if normalise(name) not in names]


def is_list_of_names(value: object) -> bool:
    return isinstance(value, list) and all(map(is_filled, value))


def id_problems(ids: list[str], file: str) -> list[str]:
    if any(not SCENE_ID.fullmatch(i) for i in ids):
        return [f"{file}: the ids look like 01-the-key"]
    if [int(i.split("-")[0]) for i in ids] != list(range(1, len(ids) + 1)):
        return [f"{file}: number the ids 01, 02, 03... in reading order"]
    return []


def length_problems(scenes: list[dict], target_words: int, file: str) -> list[str]:
    lengths = [s.get("words") for s in scenes]
    if any(not is_whole(n) or not 1 <= n <= target_words for n in lengths):
        return [f"{file}: every part needs 'words', a whole number, 1 to {target_words}"]
    total = sum(lengths)
    if abs(total - target_words) > TOTAL_WORDS_TOLERANCE * target_words:
        return [f"{file}: the parts add up to {total} words; the target is {target_words}"]
    return []


def _question_problems(ids: list[str], scenes: list[dict], left_open: dict) -> list[str]:
    """Each question a scene opens is closed later, or left open with a reason."""
    problems, pending = [], {}
    for scene_id, scene in zip(ids, scenes, strict=True):
        closes = scene.get("closes", [])
        if not isinstance(closes, list):
            problems.append(f"outline {scene_id}: 'closes' is a list of question ids")
        for question in closes if isinstance(closes, list) else []:
            if pending.pop(str(question), None) is None:
                problems.append(f"outline {scene_id}: closes '{question}', which is not open")
        for question in objects(scene.get("opens")):
            problems += missing_fields(question, ("id", "question"), f"outline {scene_id} opens")
            pending[str(question.get("id"))] = scene_id
    if not objects(scenes[0].get("opens")):
        problems.append("outline: the first scene opens no question")
    problems += [f"outline: '{q}' opens in {where} and never closes; close it or give the reason "
                 "in left_open" for q, where in pending.items() if not is_filled(left_open.get(q))]
    return problems
