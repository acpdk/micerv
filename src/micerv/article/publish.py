"""The finished article as Markdown and HTML, its sources, and the record of what was checked."""

from __future__ import annotations

import json
import re
from pathlib import Path

from micerv import export
from micerv.article import sources, verify
from micerv.article.sentences import LINK
from micerv.design import is_filled, mapping, objects
from micerv.flow.files import Work
from micerv.language import is_right_to_left

ADDRESS = re.compile(r"\w+://\S*|\bwww\.\S+|\][(\[]\S*|^[ \t]*\[[^\]\n]+\]:.*|<a\b[^>]*",
                     re.IGNORECASE | re.MULTILINE)
HEADING = re.compile(r"(#{1,6})[ \t]+(.+)")
HEADING_LINE = re.compile(r"^[ \t]*#{1,6}[ \t]+.+$", re.MULTILINE)
ITEM = re.compile(r"[-*+][ \t]+(.+)")
NUMBERED = re.compile(r"\d{1,3}[.)][ \t]+(.+)")
MARKDOWN = re.compile(r"([\\`*_\[\]<>&#|~])")
HELD = re.compile("\ue000(\\d+)\ue001")  # where a link was, while the emphasis is put in
STYLE = ("body{max-width:42rem;margin:2rem auto;padding:0 1rem;font:1.1rem/1.6 Georgia,serif}"
         ".standfirst{font-size:1.25rem}")


def link_problems(root: Path, scenes: dict[str, str]) -> list[str]:
    """A link goes to a source that was read, so a made-up address never gets out."""
    links = [(scene, hit[2]) for scene, text in scenes.items() for hit in LINK.finditer(text)]
    saved = {s["url"] for s in sources.cards(root)} if links else set()
    return [f"{scene}: the link {url} is not the address of a saved source"
            for scene, url in links if url not in saved] + \
        [f"{scene}: {hit.group()[:200]} is not written as [words](address)"
         for scene, text in scenes.items() for hit in ADDRESS.finditer(LINK.sub(r"\1", text))]


def _references(work: Work, notes: dict[str, dict | None]) -> list[dict]:
    """The sources that support something, in the order the article uses them."""
    used = dict.fromkeys(str(e["source"]) for _, _, claim in verify.claims(notes)
                         if claim["verdict"] == "supported" for e in claim["evidence"])
    cards = {c["id"]: c for c in sources.cards(work.root)}
    publishers = {str(s.get("id")): s for s in objects(work.dossier.get("sources"))}
    return [{**cards[i], "publisher": str(publishers.get(i, {}).get("publisher") or ""),
             "date": str(publishers.get(i, {}).get("date") or "")} for i in used if i in cards]


def content_hash(work: Work, notes: dict[str, dict | None]) -> str:
    seen = [export.content_hash(work.brief, work.scenes),
            mapping(work.brief.get("article")).get("standfirst"),
            work.plan.get("sources_heading"), notes, _references(work, notes),
            work.dossier.get("not_found")]
    return export.digest(json.dumps(seen).encode())


def _inline(text: str) -> str:
    """Emphasis and links; only web addresses, because the page may be opened anywhere."""
    links = []

    def hold(hit: re.Match[str]) -> str:
        links.append(hit)
        return f"\ue000{len(links) - 1}\ue001"

    def link(hit: re.Match[str]) -> str:
        words, address = links[int(hit[1])].groups()
        return f'<a href="{export.escaped(address)}">{export.inline(words)}</a>' \
            if address.startswith(("https://", "http://")) else export.inline(words)
    held = LINK.sub(hold, re.sub("[\ue000\ue001]", "", text))
    return HELD.sub(link, export.inline(held))


def _block(block: str) -> str:
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    if len(lines) == 1 and (heading := HEADING.fullmatch(lines[0])):
        level = max(len(heading[1]), 2)  # the only first level is the title
        return f"<h{level}>{_inline(heading[2])}</h{level}>"
    for tag, form in (("ul", ITEM), ("ol", NUMBERED)):
        if all(items := [form.fullmatch(line) for line in lines]):
            return f"<{tag}>" + "".join(f"<li>{_inline(i[1])}</li>" for i in items) + f"</{tag}>"
    return f"<p>{_inline(' '.join(lines))}</p>"


def _blocks(text: str) -> list[str]:
    apart = HEADING_LINE.sub(lambda hit: f"\n\n{hit.group()}\n\n", text)
    return [_block(b) for b in re.split(r"\n\s*\n", apart) if b.strip()]


def _html(brief: dict, scenes: dict[str, str], heading: str, references: list[dict]) -> str:
    language, title = brief["language"], export.escaped(brief["title"])
    direction = "rtl" if is_right_to_left(language, "".join(scenes.values())) else "ltr"
    standfirst, author = mapping(brief.get("article")).get("standfirst"), brief.get("author")
    body = [f"<h1>{title}</h1>"]
    body += [f'<p class="standfirst">{export.escaped(standfirst)}</p>'] \
        if is_filled(standfirst) else []
    body += [f"<p>{export.escaped(author)}</p>"] if is_filled(author) else []
    body += [block for text in scenes.values() for block in _blocks(text)]
    if references:
        body.append(f"<h2>{export.escaped(heading)}</h2><ul>" + "".join(
            f"<li>{_reference_html(source)}</li>" for source in references) + "</ul>")
    return (f'<!DOCTYPE html>\n<html lang="{language}" dir="{direction}"><head>'
            f'<meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f"<title>{title}</title><style>{STYLE}</style></head>\n<body><article>\n"
            + "\n".join(body) + "\n</article></body></html>\n")


def _details(source: dict) -> str:
    details = ", ".join(d for d in (source["publisher"], source["date"]) if d)
    return f"({details})" if details else ""


def _reference_html(source: dict) -> str:
    title = export.escaped(_name(source))
    shown = f'<a href="{export.escaped(source["url"])}">{title}</a>' if source["url"] else title
    return f"{shown} {export.escaped(_details(source))}".rstrip()


def _reference_markdown(source: dict) -> str:
    title = _markdown_text(_name(source))
    shown = f"[{title}]({_address(source['url'])})" if source["url"] else title
    return f"- {shown} {_markdown_text(_details(source))}".rstrip()


def _name(source: dict) -> str:
    return " ".join((source["title"] or source["url"]).split())[:300]


def _markdown_text(text: str) -> str:
    """The words of a page, which may hold marks that would turn into a link or HTML."""
    return MARKDOWN.sub(r"\\\1", " ".join(text.split()))


def _address(url: str) -> str:
    return re.sub(r"[()<>\s\"]", lambda hit: f"%{ord(hit.group()):02X}", url)


def _markdown(brief: dict, scenes: dict[str, str], heading: str, references: list[dict]) -> str:
    standfirst, author = mapping(brief.get("article")).get("standfirst"), brief.get("author")
    blocks = [f"# {brief['title']}", *([f"**{standfirst}**"] if is_filled(standfirst) else []),
              *([str(author)] if is_filled(author) else []), *(t.strip() for t in scenes.values())]
    if references:
        blocks += [f"## {heading}", "\n".join(map(_reference_markdown, references))]
    return "\n\n".join(blocks) + "\n"


def _record(work: Work, notes: dict[str, dict | None], references: list[dict]) -> str:
    """For whoever signs the article: what each sentence stands on, to look it up by hand."""
    shown = _markdown_text
    lines = [f"# What was checked: {shown(work.brief['title'])}", "",
             "Checked by a model against the sources saved. No person has checked it."]
    for part, note in notes.items():
        lines += ["", f"## {part}"]
        if note is None:
            lines += ["", "Not checked."]
            continue
        for answer in note["sentences"]:
            lines += ["", f"> {shown(answer['text'])}", ""]
            lines += [line for claim in answer["claims"] for line in _claim_lines(claim)] or \
                [f"- not a claim: {shown(answer['not_a_claim'])}"]
    lines += ["", "## Sources", ""]
    lines += [f"{_reference_markdown(s)}. {s['id']}, text saved {s['got']} on {s['read_on']}."
              for s in references]
    missing = [m for m in work.dossier.get("not_found") or () if is_filled(m)]
    lines += ["", "## What no source answered", "",
              *(f"- {shown(m)}" for m in missing)] if missing else []
    return "\n".join(lines) + "\n"


def _claim_lines(claim: dict) -> list[str]:
    shown = _markdown_text
    return [f"- {claim['verdict']}: {shown(claim['says'])}",
            *(f"  - {e['source']}: \"{shown(e['quote'])}\"" for e in claim["evidence"] or ()),
            *(f"  - {name}: {shown(claim[name])}" for name in ("why", "sum", "translated")
              if is_filled(claim.get(name)))]


def build(work: Work, notes: dict[str, dict | None]) -> list[str]:
    name = f"{export.BUILD_DIR}/{export.slug(work.brief['title'])}"
    references = _references(work, notes)
    heading = str(work.plan.get("sources_heading") or "Sources")
    return export.write_files(work.root, content_hash(work, notes), {
        f"{name}.md": _markdown(work.brief, work.scenes, heading, references).encode(),
        f"{name}.html": _html(work.brief, work.scenes, heading, references).encode(),
        f"{name}-checked.md": _record(work, notes, references).encode()})
