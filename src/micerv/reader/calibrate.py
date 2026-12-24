"""Score a reading against errors planted on purpose: how many it finds, how many it invents."""

from __future__ import annotations

from micerv.design import objects
from micerv.envelope import BadInput
from micerv.quotes import find, overlap
from micerv.reader.report import contradictions, foreign_passages, forgotten_questions


def _passages(finding: dict) -> list[tuple[str, str]]:
    passages = [(finding["scene"], finding["quote"])]
    if "quote_before" in finding:
        passages.append((finding["scene_before"], finding["quote_before"]))
    return passages


def _planted(key: dict, scenes: dict[str, str]) -> list[dict]:
    planted = objects(key.get("planted"))
    if not planted:
        raise BadInput("The key lists no planted errors.")
    for item in planted:
        if not all(find(q, scenes.get(str(item.get("scene")), "")) for q in _quotes(item)):
            raise BadInput(f"Planted error '{item.get('id')}': its quotes are not in its scene.")
    return planted


def _quotes(planted: dict) -> list:
    """The altered passage and what else in the scene it makes impossible."""
    consequences = planted.get("consequences")
    return [planted.get("quote"), *(consequences if isinstance(consequences, list) else [])]


def score(reading: dict, key: dict, scenes: dict[str, str]) -> dict:
    """A planted error counts as found when a finding quotes the altered passage."""
    if reading["final"] is None:
        raise BadInput(f"Reading {reading['id']} is not finished.")
    planted = _planted(key, scenes)
    findings = contradictions(reading) + forgotten_questions(reading) + foreign_passages(reading)
    found, false_alarms = set(), []
    for finding in findings:
        hits = {str(p.get("id")) for p in planted for scene, quote in _passages(finding)
                if scene == p["scene"]
                and any(overlap(quote, q, scenes[scene]) for q in _quotes(p))}
        found |= hits
        if not hits:
            false_alarms.append(finding.get("what") or finding.get("question")
                                or finding.get("why"))
    ids = [str(p.get("id")) for p in planted]
    return {"planted": len(ids), "found": [i for i in ids if i in found],
            "missed": [i for i in ids if i not in found], "false_alarms": false_alarms}
