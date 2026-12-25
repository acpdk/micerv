"""Check what no linter sees: guarantees with tests, file sizes, skills that match the code."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from micerv.flow.stages import ARTICLE_STAGES, STORY_STAGES

ROOT = Path(__file__).resolve().parents[1]
MAX_CODE_LINES = 500
MAX_DESCRIPTION = 1024
TEST_LINE = re.compile(r"^- Test: (\S+)::(\w+)$")
GAP_LINE = re.compile(r"^- (?:Planned|Not tested): .+\((D\d+)\)$")
SKILL_HEADINGS = ("## When to use", "## Workflow", "## Review gate", "## Gotchas")


def guarantee_problems(root: Path) -> list[str]:
    debt = set(re.findall(r"^\| (D\d+) \|", (root / "docs/debt.md").read_text("utf-8"), re.M))
    problems, name, tested = [], None, True
    for line in (root / "docs/guarantees.md").read_text("utf-8").splitlines():
        if line.startswith("## "):
            problems += [] if tested else [f"{name}: names no test"]
            name, tested = line[3:], False
        elif line.startswith("- "):
            test, gap = TEST_LINE.match(line), GAP_LINE.match(line)
            tested = tested or bool(test)
            if test:
                path = root / test[1]
                if not path.is_file() or f"def {test[2]}(" not in path.read_text("utf-8"):
                    problems.append(f"{name}: no test {test[1]}::{test[2]}")
            elif not gap or gap[1] not in debt:
                problems.append(f"{name}: neither a test nor a gap with its debt row: {line}")
    return problems + ([] if tested else [f"{name}: names no test"])


def size_problems(root: Path) -> list[str]:
    listed = subprocess.run(["git", "ls-files", "*.py", "*.mjs"], cwd=root, check=True,
                            capture_output=True, text=True).stdout.splitlines()
    lines = {name: len((root / name).read_text("utf-8").splitlines()) for name in listed
             if (root / name).is_file()}
    return [f"{name}: {count} lines, the cap is {MAX_CODE_LINES}" for name, count in lines.items()
            if count > MAX_CODE_LINES]


def skill_problems(root: Path) -> list[str]:
    folders = {p.parent.name: p.read_text("utf-8") for p in root.glob("skills/*/SKILL.md")}
    agent_name = r"`(micerv-(?:writer|reader|guardian|archivist|researcher|checker|editor)\w*)`"
    agents = {p.stem for p in root.glob("agents/*.md")}
    problems = [f"stage '{s.id}' names the missing skill '{s.skill}'" for s in
                (*STORY_STAGES, *ARTICLE_STAGES)
                if s.skill not in folders]
    for name, text in folders.items():
        header = re.match(r"---\nname: (\S+)\ndescription: >\n((?:  .*\n)+)---\n", text)
        if not header or header[1] != name:
            problems.append(f"{name}: the frontmatter holds 'name' (the folder's) and "
                            "'description: >'")
            continue
        description = " ".join(header[2].split())
        says_when_not = re.search(r"\bNot (?:for|this)\b", description)
        if len(description) > MAX_DESCRIPTION or not says_when_not:
            problems.append(f"{name}: the description has a 'Not for' clause and at most "
                            f"{MAX_DESCRIPTION} characters")
        problems += [f"{name}: no section '{h}'" for h in SKILL_HEADINGS if f"\n{h}\n" not in text]
        used = set(re.findall(r"\(use ([a-z-]+)\)", description))
        problems += [f"{name}: names the missing skill '{u}'" for u in used - set(folders)]
        problems += [f"{name}: names the missing agent '{a}'" for a in
                     set(re.findall(agent_name, text)) - agents]
    return problems


def main() -> int:
    problems = guarantee_problems(ROOT) + size_problems(ROOT) + skill_problems(ROOT)
    print("\n".join([*problems, f"repository: {len(problems)} problem(s)"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
