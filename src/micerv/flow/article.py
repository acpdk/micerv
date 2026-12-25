"""The stages of an article."""

from __future__ import annotations

from micerv.article import publish, verify
from micerv.article.design import check_dossier as dossier_problems
from micerv.article.design import check_plan as plan_problems
from micerv.article.sources import Library
from micerv.flow.checks import (
    check_brief,
    check_guardian,
    check_reading,
    export_problems,
    extra_scenes,
    scene_problems,
)
from micerv.flow.files import Stage, Work
from micerv.work import DOSSIER_FILE, PLAN_FILE


def library(work: Work) -> Library:
    return Library(work.root, work.brief["article"]["first_hand"])


def check_dossier(work: Work) -> list[str]:
    if not work.dossier:
        return check_brief(work) or [f"{DOSSIER_FILE} does not exist"]
    return check_brief(work) or dossier_problems(work.dossier, library(work))


def check_plan(work: Work) -> list[str]:
    if not work.plan:
        return [f"{PLAN_FILE} does not exist"]
    return check_brief(work) or plan_problems(work.plan, work.dossier, work.brief)


def check_draft(work: Work) -> list[str]:
    return scene_problems(work, list(work.planned())) + extra_scenes(work) + \
        publish.link_problems(work.root, work.scenes)


def verified(work: Work) -> dict[str, dict | None]:
    return verify.load(work.root, verify.parts(work.brief, work.scenes), library(work))


def check_facts(work: Work) -> list[str]:
    return verify.problems(verified(work))


def check_delivery(work: Work) -> list[str]:
    return export_problems(work, publish.content_hash(work.root, work.brief, work.plan,
                                                      work.scenes, verified(work)))


ARTICLE_STAGES = (
    Stage("brief", "The person's answers", "micerv-start",
          "Ask the kickoff questions of the skill and write work.json.", check_brief),
    Stage("dossier", "What the sources say", "article-research",
          "Have a micerv-researcher find and save the sources and write docs/dossier.json.",
          check_dossier),
    Stage("plan", "What only this article says, and in which order", "article-structure",
          "Write docs/plan.json: the angle, the headline and the opening past the obvious ones, "
          "how it talks, and the sections with the facts each one stands on.", check_plan),
    Stage("draft", "Every section", "article-writing",
          "Write the sections in text/, all by the same worker.", check_draft),
    Stage("facts", "Every sentence checked in the sources", "fact-check",
          "If claims are listed as beyond, false or unsupported, fix the text first (skill "
          "revision). Then a new micerv-checker checks each part that lacks it: `micerv verify "
          "next`.", check_facts),
    Stage("reading", "The reader bot reads the whole text", "reader-bot",
          "If findings of a reading are listed, fix the text first (skill revision). Then have a "
          "new reader read it whole: `micerv read start`.", check_reading),
    Stage("guardian", "The editor accepts the text", "article-editing",
          "If findings of the editor are listed, fix the text first (skill revision), which needs "
          "the facts and the reading again. Otherwise a new micerv-editor judges it with `micerv "
          "judge`.", check_guardian),
    Stage("delivery", "The finished text", "micerv-start",
          "Run `micerv export`, then tell the person what no human has read or checked yet.",
          check_delivery),
)
