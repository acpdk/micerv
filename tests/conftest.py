"""A small finished work and the notes of a reader, built for the tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

SCENE_1 = ("Marta tiene doce años y una llave de cobre en el bolsillo. "
           "Nadie sabe qué puerta abre esa llave.")
SCENE_2 = ("Marta cumple trece años el lunes. La llave de cobre abre el armario de la abuela, "
           "y dentro solo hay otra llave.")
SCENES = {"01-the-key": SCENE_1, "02-the-wardrobe": SCENE_2}


def scene_note(scene: str, text: str, **changes) -> dict:
    return {"scene": scene, "facts": [], "opens": [], "closes": [], "contradictions": [],
            "foreign": [], "tension": 60, "keep_reading": True,
            "weakest": {"quote": text[:30], "why": "plain"},
            **changes}


def first_note(**changes) -> dict:
    return scene_note("01-the-key", SCENE_1, **{
        "facts": [{"subject": "Marta", "attribute": "age", "value": "12",
                   "quote": "Marta tiene doce años"}],
        "opens": [{"id": "door", "question": "What does the key open?",
                   "quote": "qué puerta abre esa llave"}], **changes})


def second_note(**changes) -> dict:
    return scene_note("02-the-wardrobe", SCENE_2, **{
        "facts": [{"subject": "Marta", "attribute": "age", "value": "13",
                   "quote": "cumple trece años"}],
        "closes": [{"id": "door", "quote": "abre el armario de la abuela"}], **changes})


def final_note(**changes) -> dict:
    return {"conflicts": [{"id": "c1", "verdict": "change", "why": "It is her birthday."}],
            "open_questions": [], "contradictions": [],
            "ending": {"earned": True, "why": "One key leads to another.",
                       "quote": "dentro solo hay otra llave"}, **changes}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def write_scenes(root: Path, scenes: dict[str, str]) -> None:
    (root / "text").mkdir(exist_ok=True)
    for name, text in scenes.items():
        (root / "text" / f"{name}.md").write_text(text, encoding="utf-8")


def valid_brief() -> dict:
    return {"format": 1, "kind": "short-story", "language": "es-ES", "mode": "one-shot",
            "title": "La llave & el armario", "audience": "adultos", "target_words": 1000,
            "soul": {"seed": "Mi abuela guardaba llaves sin puerta.", "emotion": "ternura",
                     "odd_rule": "Cada llave abre otra llave."}}


def valid_soul() -> dict:
    decision = {"obvious": ["uno", "dos", "tres", "cuatro", "cinco"], "chosen": "otra cosa",
                "reason": "Viene de la semilla."}
    return {"decisions": [{"id": i, **decision} for i in ("premise", "narrator", "ending",
                                                         "title")],
            "language": {"variety": "a village in Cuenca, today", "address": "tú; usted to the old",
                         "telling": "facts first, the joke last", "dialogue": "—",
                         "slang": [{"say": s, "means": "x", "who": "Marta"}
                                   for s in ("majo", "vale", "apañado")],
                         "foreign": [{"say": f"rodó los ojos {n}", "instead": "resopló"}
                                     for n in range(5)]},
            "voice": {"narrator": "third person", "tense": "present",
                      "rules": ["short", "dry", "no adjectives in pairs"]},
            "characters": [{"name": "Marta", "want": "open it", "habit": "counts",
                            "avoids": "her mother", "voice": "questions"}],
            "allowed_cliches": {}}


def valid_outline() -> dict:
    return {"scenes": [
        {"id": "01-the-key", "goal": "hide the key", "turn": "it is seen", "words": 500,
         "who": ["Marta", "la llave"],
         "opens": [{"id": "door", "question": "What does it open?"}], "closes": []},
        {"id": "02-the-wardrobe", "goal": "open it", "turn": "another key", "words": 500,
         "who": ["Marta"],
         "opens": [], "closes": ["door"]}], "left_open": {}}


def memory_note(scene: str, **changes) -> dict:
    """What an archivist says of a scene that has nothing to remember."""
    return {"scene": scene, "summary": "Pasa algo.", "where": "casa", "present": [], "when": None,
            "facts": [], "new_subjects": [], "learns": [], "acts_on": [], "opens": [],
            "closes": [], "missing": [], **changes}


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """A work whose design passes and that has no prose."""
    write_json(tmp_path / "work.json", valid_brief())
    write_json(tmp_path / "docs/soul.json", valid_soul())
    write_json(tmp_path / "docs/outline.json", valid_outline())
    return tmp_path


@pytest.fixture
def text(tmp_path: Path) -> Path:
    """A folder with two scenes and no work around it."""
    write_scenes(tmp_path, SCENES)
    return tmp_path
