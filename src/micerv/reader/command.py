"""Run a reader as an outside command. It gets the prompt and is not told where the work is."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import tempfile
from collections.abc import Callable

from micerv.envelope import BadInput
from micerv.work import parse_object

MAX_ATTEMPTS = 3
TIMEOUT_SECONDS = 600
FOLDER_VARIABLES = ("PWD", "OLDPWD", "CLAUDE_PROJECT_DIR")  # they name the work's folder


def answer_from(output: str) -> dict:
    """The JSON object in a model's answer, with or without a code fence around it."""
    start, end = output.find("{"), output.rfind("}")
    if start < 0 or end < start:
        raise BadInput("The answer holds no JSON object.")
    return parse_object(output[start:end + 1], "the answer")


def ask(command: str, prompt: str) -> str:
    if not command.strip():
        raise BadInput("The reader command is empty.")
    try:
        # Windows programs split their own command line. Neither way goes through a shell.
        arguments = command if os.name == "nt" else shlex.split(command)
    except ValueError as error:
        raise BadInput(f"The reader command cannot be read: {error}") from error
    environment = {k: v for k, v in os.environ.items() if k not in FOLDER_VARIABLES}
    with tempfile.TemporaryDirectory() as empty_folder:
        try:
            result = subprocess.run(arguments, input=prompt, capture_output=True, encoding="utf-8",
                                    errors="replace", cwd=empty_folder, env=environment,
                                    timeout=TIMEOUT_SECONDS, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise BadInput(f"The reader command failed: {error}") from error
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()[-300:]
        raise BadInput(f"The reader command ended with exit {result.returncode}: {detail}")
    return result.stdout


def answer_step(command: str, step: dict, save: Callable[[dict], object]) -> None:
    """Ask until `save` takes the answer; each retry carries what was wrong."""
    prompt = json.dumps(step, ensure_ascii=False, indent=1)
    correction = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        output = ask(command, prompt + correction)
        try:
            save(answer_from(output))
            return
        except BadInput as error:
            if attempt == MAX_ATTEMPTS:
                raise BadInput(f"No valid answer after {MAX_ATTEMPTS} attempts: {error.summary}",
                               error.problems) from error
            wrong = "\n".join([error.summary, *error.problems])
            correction = f"\n\nYour previous answer:\n{output}\n\nWas refused:\n{wrong}"
