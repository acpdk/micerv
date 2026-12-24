import json

import pytest
from conftest import valid_brief, write_json, write_scenes

from micerv.cli import main
from micerv.flow import hooks, stages
from micerv.guardian import record, standing_problems
from micerv.reader import session
from micerv.work import read_scenes

OPENING = "Marta guarda una llave de cobre en el bolsillo del abrigo. "
SECOND = "Marta abre el armario grande de la abuela y encuentra otra llave. "


def full_text(sentence: str) -> str:
    return sentence * (500 // len(sentence.split()))


def note(scene, text, **changes):
    return {"scene": scene, "facts": [], "opens": [], "closes": [], "contradictions": [],
            "tension": 60, "keep_reading": True, "weakest": {"quote": text[:30], "why": "x"},
            **changes}


def current(root):
    stage, _ = stages.evaluate(stages.load(root))
    return stage.id if stage else None


def read(root, trial):
    scenes = read_scenes(root / "text")
    question = {"id": "q", "question": "What for?", "quote": "una llave de cobre"}
    reading = session.start(root, root / "text", "tester", trial)["id"]
    names = list(scenes)[:1] if trial else list(scenes)
    for index, name in enumerate(names):
        extra = {"opens": [question]} if index == 0 else {
            "closes": [{"id": "q", "quote": "encuentra otra llave"}]}
        session.add_note(root, reading, note(name, scenes[name], **extra))
    session.add_note(root, reading, {
        "conflicts": [], "open_questions": [], "contradictions": [],
        "ending": {"earned": True, "why": "yes", "quote": scenes[names[-1]][:30]}})


def judge(root, verdict="accept"):
    scenes = read_scenes(root / "text")
    passage = {"scene": "01-the-key", "quote": OPENING, "why": "only here", "problem": "flat",
               "fix": "cut"}
    return record(root, scenes, {"verdict": verdict, "by": "tester",
                                 "findings": [passage] if verdict == "fix" else [],
                                 "strongest": [passage] * 3})


def tool(root, **tool_input):
    raw = json.dumps({"cwd": str(root), "tool_input": tool_input})
    return "deny" in hooks.run("PreToolUse", raw)


def stop(root):
    return hooks.run("Stop", json.dumps({"cwd": str(root)}))


def test_a_whole_work_walks_every_stage(work, monkeypatch, capsys):
    monkeypatch.chdir(work)
    assert current(work) == "trial"
    write_scenes(work, {"01-the-key": full_text(OPENING)})
    assert current(work) == "trial"
    read(work, trial=True)
    assert current(work) == "draft"
    write_scenes(work, {"02-the-wardrobe": full_text(SECOND)})
    assert current(work) == "reading"
    assert main(["export"]) == 1
    read(work, trial=False)
    assert current(work) == "guardian"
    judge(work)
    assert current(work) == "delivery"
    assert main(["export"]) == 0
    assert current(work) is None
    assert (work / "build/la-llave-el-armario.epub").is_file()
    write_scenes(work, {"02-the-wardrobe": full_text(SECOND) + "Fin."})
    assert current(work) == "reading"
    capsys.readouterr()


def test_the_design_stages_come_first(work):
    (work / "docs/outline.json").unlink()
    assert current(work) == "outline"
    (work / "docs/soul.json").unlink()
    assert current(work) == "soul"
    write_json(work / "work.json", {})
    assert current(work) == "brief"


def test_a_fix_stands_until_the_text_changes(work):
    write_scenes(work, {"01-the-key": full_text(OPENING)})
    judge(work, "fix")
    judge(work, "accept")
    assert standing_problems(work, read_scenes(work / "text"))


def test_prose_is_locked_until_its_design_passes(work):
    first, second = str(work / "text/01-the-key.md"), str(work / "text/02-the-wardrobe.md")
    assert not tool(work, file_path=first)
    assert tool(work, file_path=second)
    assert not tool(work, file_path=str(work / "docs/notes.md"))
    (work / "docs/outline.json").unlink()
    assert tool(work, file_path=first)
    assert tool(work, command="cat > text/01-the-key.md <<'E'\nHola\nE")
    (work / "docs/soul.json").write_text("{broken", encoding="utf-8")
    assert tool(work, file_path=first)


@pytest.mark.parametrize("command", [
    "echo '{}' > .micerv/verdicts/v001.json", "rm -rf .micerv/readings",
    "cd text && cp x ../.micerv/readings/r001.json", "sed -i s/a/b/ .micerv/readings/r001.json",
    "python3 -c 'open(\".micerv/export.json\", \"w\")'", "find .micerv -delete",
    "cat x | tee .micerv/a.json"])
def test_evidence_cannot_be_written_by_hand(work, command):
    assert tool(work, command=command)
    assert tool(work, file_path=str(work / ".micerv/verdicts/v001.json"))


@pytest.mark.parametrize("command", [
    "cat .micerv/readings/r001.json | head", "git add .micerv docs && git commit -m x",
    "micerv read note r001 < /tmp/note.json", "ls .micerv/readings 2>&1", "grep -r fix .micerv"])
def test_evidence_can_be_read_and_committed(work, command):
    assert not tool(work, command=command)


def test_a_one_shot_run_is_held_three_times_on_the_same_problems(work):
    answers = [stop(work) for _ in range(4)]
    assert ['"block"' in a for a in answers] == [True, True, True, False]
    assert "last hold" in answers[2]


def test_a_guided_work_and_the_kickoff_are_never_held(work):
    write_json(work / "work.json", {**valid_brief(), "mode": "guided"})
    assert stop(work) == ""
    write_json(work / "work.json", {"mode": "one-shot"})
    assert stop(work) == ""


def test_hooks_say_nothing_outside_a_work_and_never_crash(tmp_path):
    for event in hooks.EVENTS:
        for raw in ("", "[]", "{", json.dumps({"cwd": str(tmp_path)}), '{"cwd": 3}'):
            assert hooks.run(event, raw) == "" or "could not check" in hooks.run(event, raw)


def test_the_session_starts_with_the_stage(work):
    answer = json.loads(hooks.run("SessionStart", json.dumps({"cwd": str(work)})))
    assert "stage trial" in answer["hookSpecificOutput"]["additionalContext"]
