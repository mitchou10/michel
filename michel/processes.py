"""Note chaque processus par les règles locales. Lecture seule."""

import os
import time
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime

from michel import activity, origin
from michel.activity import Activity
from michel.analysis import score
from michel.i18n import N, day
from michel.models import Event
from michel.platforms import system
from michel.platforms.base import Running
from michel.rules import Finding, check_text


@dataclass(frozen=True)
class Process:
    event: Event
    pid: int
    name: str
    user: str
    parent: str
    program: str  # vide si le système ne nous laisse pas le lire
    memory: int  # octets
    cpu: float  # pourcentage moyen depuis le démarrage
    activity: Activity = Activity()


def check_process(command: str, program: str) -> list[Finding]:
    return check_text(command) + system().process_signs(command, program)


def _judge(running: Running) -> Process:
    command = " ".join(running.argv)
    source, code = running.origin, running.script
    found = check_process(command, running.program)
    opened = code is not None and (not code or source.unknown)
    program = running.program or running.argv[0]
    interactive = code is None and origin.interprets(program)
    found += activity.check(running.activity, source.unknown, opened or interactive)
    event = score(N("processus"), command, found, 90, source=source)
    started = datetime.fromtimestamp(time.time() - running.age)
    event = replace(
        event,
        time=f"{day(started)} {started:%H:%M}",
        # Seuls tes propres processus peuvent être arrêtés, et pas Michel lui-même.
        pid=running.pid if running.mine and running.pid != os.getpid() else 0,
        started=running.started,
    )
    return Process(
        event=event,
        pid=running.pid,
        name=running.name,
        user=running.user,
        parent=running.parent,
        program=running.program,
        memory=running.memory,
        cpu=running.cpu,
        activity=running.activity,
    )


def scan(only: Iterable[int] | None = None) -> list[Process]:
    """Tous les processus, ou ceux de `only` : les plus suspects d'abord, puis les
    plus gourmands.
    """
    found = [_judge(running) for running in system().processes(only)]
    return sorted(found, key=lambda p: (p.event.trust, -p.cpu, -p.memory))


class Sentry:
    """Repère les processus suspects, déjà là ou nouveaux. Un signalement chacun."""

    def __init__(self) -> None:
        self._seen: set[int] = set()
        self._reported: set[tuple] = set()

    def check(self, everything: bool = False) -> list[Process]:
        """`everything` : relit aussi les anciens, dont les signes ont pu changer."""
        pids = system().pids()
        new = pids if everything else pids - self._seen
        self._seen = pids
        found = []
        for process in scan(new) if new else []:
            # Les commandes que Michel lance ont déjà eu ton accord.
            own = process.parent.endswith(f"({os.getpid()})")
            key = (process.program or process.name, process.event.reasons)
            if (
                process.event.level in {"douteux", "dangereux"}
                and not own
                and process.pid != os.getpid()
                and key not in self._reported
            ):
                self._reported.add(key)
                found.append(process)
        return found
