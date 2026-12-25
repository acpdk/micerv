"""Check what must exist before an article is written: the dossier and the plan."""

from __future__ import annotations

from micerv.article.sources import AUTHOR, Library
from micerv.design import (
    VOICE_RULES,
    cliche_problems,
    decision_problems,
    foreign_problems,
    id_problems,
    is_filled,
    is_list_of_names,
    length_problems,
    list_problems,
    mapping,
    missing_fields,
    objects,
)

MIN_SOURCES = 3
MIN_PUBLISHERS = 2
MIN_FACTS = 5
PLAN_DECISIONS = ("angle", "headline", "opening")


def check_dossier(dossier: dict, library: Library) -> list[str]:
    problems = list_problems(dossier, ("sources", "facts", "against"), "dossier: ")
    if not is_list_of_names(dossier.get("not_found")):
        problems.append("dossier: 'not_found' is the list of what no source answers (empty when "
                        "there is nothing)")
    if problems:
        return problems
    problems = _source_problems(objects(dossier["sources"]), library)
    listed = {str(s.get("id")) for s in objects(dossier["sources"])} | {AUTHOR}
    facts, against = objects(dossier["facts"]), objects(dossier["against"])
    ids = [str(f.get("id")) for f in facts + against]
    problems += [f"dossier: the id '{i}' is used twice" for i in sorted(set(ids))
                 if ids.count(i) > 1]
    for fact in facts + against:
        where = f"dossier '{fact.get('id')}'"
        problems += missing_fields(fact, ("id", "says"), where)
        problems += library.evidence_problems(fact.get("evidence"), where)
        problems += [f"{where}: '{e.get('source')}' is not in 'sources'"
                     for e in objects(fact.get("evidence")) if str(e.get("source")) not in listed]
    if len(facts) < MIN_FACTS:
        problems.append(f"dossier: 'facts' needs at least {MIN_FACTS}")
    if not against:
        problems.append("dossier: 'against' needs what most limits or contradicts the answer; an "
                        "answer that nobody disputes has a limit too")
    return problems


def _source_problems(sources: list[dict], library: Library) -> list[str]:
    problems = []
    for source in sources:
        where = f"dossier source '{source.get('id')}'"
        problems += missing_fields(source, ("id", "publisher", "date", "why"), where)
        if not isinstance(source.get("primary"), bool):
            problems.append(f"{where}: 'primary' is true for who measured, decided, said or lived "
                            "it, and false for who tells it")
        if library.text(str(source.get("id"))) is None:
            problems.append(f"{where}: it is not saved (`micerv source list`)")
    if len({str(s.get("id")) for s in sources}) < MIN_SOURCES:
        problems.append(f"dossier: 'sources' needs at least {MIN_SOURCES}")
    if len({str(s.get("publisher")).casefold() for s in sources}) < MIN_PUBLISHERS:
        problems.append(f"dossier: the sources come from at least {MIN_PUBLISHERS} publishers")
    if not any(s.get("primary") is True for s in sources):
        problems.append("dossier: at least one source is primary")
    return problems


def check_plan(plan: dict, dossier: dict, brief: dict) -> list[str]:
    problems = list_problems(plan, ("decisions", "sections"), "plan: ")
    if problems:
        return problems
    problems = missing_fields(plan, ("answer", "sources_heading"), "plan")
    decisions = objects(plan["decisions"])
    problems += decision_problems(decisions, PLAN_DECISIONS, "plan")
    headline = next((d.get("chosen") for d in decisions if d.get("id") == "headline"), None)
    if is_filled(headline) and headline != brief["title"]:
        problems.append("plan: the headline chosen is not the 'title' of work.json")
    problems += _voice_problems(plan, brief["language"]) + cliche_problems(plan, "plan")
    sections = objects(plan["sections"])
    ids = [str(s.get("id")) for s in sections]
    problems += ["plan: 'sections' needs at least 2"] if len(ids) < 2 else id_problems(ids, "plan")
    problems += length_problems(sections, brief["target_words"], "plan")
    return problems + _fact_problems(sections, dossier)


def _voice_problems(plan: dict, tag: str) -> list[str]:
    profile, where = mapping(plan.get("language")), "plan language"
    problems = missing_fields(profile, ("variety", "address"), where)
    problems += list_problems(profile, ("foreign",), f"{where}: ") or \
        foreign_problems(profile, tag, where)
    rules = plan.get("rules")
    if not isinstance(rules, list) or sum(map(is_filled, rules)) < VOICE_RULES:
        problems.append(f"plan: 'rules' needs at least {VOICE_RULES} rules of the voice")
    return problems


def _fact_problems(sections: list[dict], dossier: dict) -> list[str]:
    """Every section stands on the dossier, and the other side is told."""
    against = {str(f.get("id")) for f in objects(dossier.get("against"))}
    known = against | {str(f.get("id")) for f in objects(dossier.get("facts"))}
    problems, used = [], set()
    for section in sections:
        where = f"plan {section.get('id')}"
        problems += missing_fields(section, ("says",), where)
        facts = section.get("facts")
        if not is_list_of_names(facts) or not facts:
            problems.append(f"{where}: 'facts' is the list of ids of the dossier it stands on")
            continue
        problems += [f"{where}: the dossier has no '{f}'" for f in facts if f not in known]
        used |= set(facts)
    if not used & against:
        problems.append("plan: no section tells anything of 'against'")
    return problems
