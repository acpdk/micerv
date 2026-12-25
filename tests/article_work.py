"""A small article whose dossier, plan and text pass, for the tests."""

from __future__ import annotations

from pathlib import Path

from conftest import write_json

from micerv.article import sources
from micerv.flow import article, stages

LAW = ("Artículo 1. El servicio de cabinas deja de ser obligatorio desde el 1 de enero de 2022.\n"
       "En 2021 quedaban 14.824 cabinas en España.")
PAPER = ("El último año se hizo menos de una llamada al día por cabina, dijo la empresa.\n"
         "«Nadie las usaba ya», contó la portavoz a este periódico.")
NOTE = "Algunos vecinos de Cuenca pidieron conservar la cabina de la plaza."
OPINION = "A mí me da pena " + "y me la seguirá dando mientras pase por la plaza " * 18 + "."
FIRST = ("## La cuenta\n\nEn 2021 quedaban 14.824 cabinas en España. El servicio dejó de ser "
         "obligatorio en 2022.\n\n" + OPINION)
SECOND = ("Algunos vecinos de Cuenca pidieron conservar la suya. ¿Y quién se acuerda ahora de "
          "ellas?\n\n" + OPINION)
SECTIONS = {"01-the-count": FIRST, "02-the-square": SECOND}


_OPINION = {"quote": OPINION, "why": "an opinion"}


def brief() -> dict:
    return {"format": 1, "kind": "blog-post", "language": "es-ES", "mode": "one-shot",
            "title": "La cabina de la plaza", "audience": "vecinos", "target_words": 400,
            "article": {"question": "¿Por qué ya no hay cabinas?", "why": "Quitaron la suya.",
                        "first_hand": ["Yo llamaba a mi madre desde la cabina los domingos."]}}


def dossier() -> dict:
    def fact(name: str, source: str, quote: str) -> dict:
        return {"id": name, "says": name, "evidence": [{"source": source, "quote": quote}]}
    return {"sources": [{"id": i, "publisher": p, "date": "2022", "primary": primary, "why": "x"}
                        for i, p, primary in (("s001", "BOE", True), ("s002", "El Diario", False),
                                              ("s003", "Ayuntamiento", True))],
            "facts": [fact("count", "s001", "En 2021 quedaban 14.824 cabinas"),
                      fact("law", "s001", "deja de ser obligatorio"),
                      fact("calls", "s002", "menos de una llamada al día"),
                      fact("nobody", "s002", "Nadie las usaba ya"),
                      fact("mother", "author", "llamaba a mi madre desde la cabina")],
            "against": [fact("neighbours", "s003", "pidieron conservar la cabina")],
            "not_found": []}


def plan() -> dict:
    decision = {"obvious": ["uno", "dos", "tres", "cuatro", "cinco"], "reason": "x"}
    return {"answer": "Porque nadie estaba obligado a pagarlas.", "sources_heading": "Fuentes",
            "decisions": [{"id": "angle", "chosen": "la cuenta", **decision},
                          {"id": "headline", "chosen": "La cabina de la plaza", **decision},
                          {"id": "opening", "chosen": "el número", **decision}],
            "language": {"variety": "Spain, today", "address": "tú",
                         "foreign": [{"say": f"hacer sentido {n}", "instead": "tener sentido"}
                                     for n in range(5)]},
            "rules": ["corto", "sin adjetivos dobles", "primero el dato"],
            "sections": [{"id": "01-the-count", "says": "how many", "words": 200,
                          "facts": ["count", "law"]},
                         {"id": "02-the-square", "says": "who wanted it", "words": 200,
                          "facts": ["neighbours"]}]}


def checks() -> dict[str, dict]:
    def claim(quote: str, source: str, words: str, **more) -> dict:
        return {"quote": quote, "verdict": "supported",
                "evidence": [{"source": source, "quote": words}], **more}
    return {
        "headline": {"part": "headline", "claims": [], "rest": [
            {"quote": "La cabina de la plaza", "why": "it names the subject"}]},
        "01-the-count": {"part": "01-the-count", "rest": [_OPINION], "claims": [
            claim("En 2021 quedaban 14.824 cabinas en España", "s001",
                  "En 2021 quedaban 14.824 cabinas en España"),
            claim("El servicio dejó de ser obligatorio en 2022", "s001",
                  "deja de ser obligatorio desde el 1 de enero de 2022")]},
        "02-the-square": {"part": "02-the-square", "claims": [
            claim("Algunos vecinos de Cuenca pidieron conservar la suya", "s003",
                  "Algunos vecinos de Cuenca pidieron conservar la cabina")],
            "rest": [{"quote": "¿Y quién se acuerda ahora de ellas?", "why": "a question"},
                     _OPINION]}}


def write_article(root: Path) -> Path:
    """Up to the plan, with three sources saved."""
    write_json(root / "work.json", brief())
    for title, text in (("Ley", LAW), ("Noticia", PAPER), ("Pleno", NOTE)):
        sources.save(root, f"https://example.org/{title}", title, text, sources.DOWNLOADED)
    write_json(root / "docs/dossier.json", dossier())
    write_json(root / "docs/plan.json", plan())
    return root


def library(root: Path) -> sources.Library:
    return article.library(stages.load(root))
