"""Questions posées à PowerShell. Il répond par une ligne de JSON à la fois."""

import json
import os
import subprocess
from collections.abc import Iterator

from michel.platforms.windows import commands

MAX_ASK = 30_000  # Windows accepte 32 767 caractères par variable
_TIMEOUT = 60
_START = """$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
"""


def ask(script: str, question: str) -> str:
    """`question` arrive par une variable, jamais dans la commande : le nom d'un
    fichier ne peut donc pas devenir une commande. « » si PowerShell n'a pas répondu.
    """
    if len(question) > MAX_ASK:
        return ""
    try:
        done = subprocess.run(
            [commands.powershell(), *commands.arguments(_START + script)],
            env={**os.environ, "MICHEL_ASK": question},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=_TIMEOUT,
            creationflags=commands.NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.decode(errors="replace")


def lines(answer: str) -> Iterator[dict]:
    for line in answer.splitlines():
        try:
            data = json.loads(line)
        except ValueError:
            continue
        if isinstance(data, dict):
            yield data
