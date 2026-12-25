"""The finished article as Markdown and HTML, its sources, and the record of what was checked."""

from __future__ import annotations

import json
import re
from pathlib import Path

from micerv import export
from micerv.article import sources
from micerv.article.verify import LINK
from micerv.design import is_filled, mapping, objects
from micerv.language import is_right_to_left

HEADING = re.compile(r"(#{2,4})[ \t]+(.+)")
ITEM = re.compile(r"[-*][ \t]+(.+)")
STYLE = ("body{max-width:42rem;margin:2rem auto;padding:0 1rem;font:1.1rem/1.6 Georgia,serif}"
         ".standfirst{font-size:1.25rem}")


def link_problems(root: Path, scenes: dict[str, str]) -> list[str]:
    """A link goes to a source that was read, so a made-up address never gets out."""
    links = [(scene, hit[2]) for scene, text in scenes.items() for hit in LINK.finditer(text)]
    if not links:
        return []
    saved = {s["url"] for s in sources.cards(root)}
    return [f"{scene}: the link {url} is not the address of a saved source"
            for scene, url in links if url not in saved]


def _references(root: Path, dossier: dict, notes: dict[str, dict | None]) -> list[dict]:
    """The sources that support something, in the order the article uses them."""
    used = dict.fromkeys(str(e["source"]) for note in notes.values() if note
                         for c in note["claims"] if c["verdict"] == "supported"
                         for e in c["evidence"])
    cards = {c["id"]: c for c in sources.cards(root)}
    publishers = {str(s.get("id")): s for s in objects(dossier.get("sources"))}
    return [{**cards[i], "publisher": str(publishers.get(i, {}).get("publisher") or ""),
             "date": str(publishers.get(i, {}).get("date") or "")} for i in used if i in cards]


def _reference_line(source: dict, link: str) -> str:
    details = ", ".join(d for d in (source["publisher"], source["date"]) if d)
    return f"{link} ({details})" if details else link


def content_hash(root: Path, brief: dict, plan: dict, scenes: dict[str, str],
                 notes: dict[str, dict | None]) -> str:
    seen = [export.content_hash(brief, scenes), mapping(brief.get("article")).get("standfirst"),
            plan.get("sources_heading"), notes, [c["id"] for c in sources.cards(root)]]
    return export.digest(json.dumps(seen).encode())


def _inline(text: str) -> str:
    """Emphasis and links; only web addresses, because the page may be opened anywhere."""
    pieces, last = [], 0
    for hit in LINK.finditer(text):
        address = hit[2] if hit[2].startswith(("https://", "http://")) else ""
        pieces += [export.inline(text[last:hit.start()]),
                   f'<a href="{export.escaped(address)}">{export.inline(hit[1])}</a>' if address
                   else export.inline(hit[1])]
        last = hit.end()
    return "".join([*pieces, export.inline(text[last:])])


def _block(block: str) -> str:
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    if len(lines) == 1 and (heading := HEADING.fullmatch(lines[0])):
        level = len(heading[1])
        return f"<h{level}>{_inline(heading[2])}</h{level}>"
    if all(items := [ITEM.fullmatch(line) for line in lines]):
        return "<ul>" + "".join(f"<li>{_inline(i[1])}</li>" for i in items) + "</ul>"
    return f"<p>{_inline(' '.join(lines))}</p>"


def _html(brief: dict, scenes: dict[str, str], heading: str, references: list[dict]) -> str:
    language, title = brief["language"], export.escaped(brief["title"])
    direction = "rtl" if is_right_to_left(language, "".join(scenes.values())) else "ltr"
    standfirst, author = mapping(brief.get("article")).get("standfirst"), brief.get("author")
    body = [f"<h1>{title}</h1>"]
    body += [f'<p class="standfirst">{export.escaped(standfirst)}</p>'] \
        if is_filled(standfirst) else []
    body += [f"<p>{export.escaped(author)}</p>"] if is_filled(author) else []
    body += [_block(b) for text in scenes.values() for b in re.split(r"\n\s*\n", text)
             if b.strip()]
    if references:
        lines = [_reference_line({**s, "publisher": export.escaped(s["publisher"]),
                                  "date": export.escaped(s["date"])},
                                 _inline(f"[{_link_text(s)}]({s['url']})")) for s in references]
        body.append(f"<h2>{export.escaped(heading)}</h2><ul>"
                    + "".join(f"<li>{line}</li>" for line in lines) + "</ul>")
    return (f'<!DOCTYPE html>\n<html lang="{language}" dir="{direction}"><head>'
            f'<meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f"<title>{title}</title><style>{STYLE}</style></head>\n<body><article>\n"
            + "\n".join(body) + "\n</article></body></html>\n")


def _link_text(source: dict) -> str:
    return re.sub(r"[\[\]\n]", " ", source["title"] or source["url"])[:300]


def _markdown(brief: dict, scenes: dict[str, str], heading: str, references: list[dict]) -> str:
    standfirst, author = mapping(brief.get("article")).get("standfirst"), brief.get("author")
    blocks = [f"# {brief['title']}", *([f"**{standfirst}**"] if is_filled(standfirst) else []),
              *([str(author)] if is_filled(author) else []), *(t.strip() for t in scenes.values())]
    if references:
        blocks += [f"## {heading}", "\n".join(
            "- " + _reference_line(s, f"[{_link_text(s)}]({s['url']})") for s in references)]
    return "\n\n".join(blocks) + "\n"


def _record(brief: dict, dossier: dict, notes: dict[str, dict | None],
            references: list[dict]) -> str:
    """For whoever signs the article: what each sentence stands on, to look it up by hand."""
    lines = [f"# What was checked: {brief['title']}", "",
             "Checked by a model against the sources saved. No person has checked it."]
    for part, note in notes.items():
        lines += ["", f"## {part}"]
        if note is None:
            lines.append("Not checked.")
            continue
        for claim in note["claims"]:
            lines += ["", f"- {claim['verdict']}: \"{claim['quote']}\""]
            lines += [f"  - {e['source']}: \"{e['quote']}\"" for e in claim["evidence"] or ()]
            lines += [f"  - {name}: {claim[name]}" for name in ("how", "why")
                      if is_filled(claim.get(name))]
        lines += [f"- not a claim: \"{r['quote']}\" ({r['why']})" for r in note["rest"]]
    lines += ["", "## Sources", ""]
    lines += [f"- {s['id']}: {s['title']}, {s['publisher']}, {s['date']}, {s['url']}. Text saved "
              f"{s['got']} on {s['read_on']}." for s in references]
    missing = [m for m in dossier.get("not_found") or () if is_filled(m)]
    lines += ["", "## What no source answered", "", *(f"- {m}" for m in missing)] if missing else []
    return "\n".join(lines) + "\n"


def build(root: Path, brief: dict, dossier: dict, plan: dict, scenes: dict[str, str],
          notes: dict[str, dict | None]) -> list[str]:
    name = f"{export.BUILD_DIR}/{export.slug(brief['title'])}"
    references = _references(root, dossier, notes)
    heading = str(plan.get("sources_heading") or "Sources")
    return export.write_files(root, content_hash(root, brief, plan, scenes, notes), {
        f"{name}.md": _markdown(brief, scenes, heading, references).encode(),
        f"{name}.html": _html(brief, scenes, heading, references).encode(),
        f"{name}-checked.md": _record(brief, dossier, notes, references).encode()})
