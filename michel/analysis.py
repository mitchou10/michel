"""Transforme les constats des règles en événement noté."""

import itertools
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from michel import rules
from michel.i18n import N
from michel.models import Event
from michel.rules import Finding, check_file, check_text

_ids = itertools.count(1)
_ADVICE = {
    "dangereux": N("À éviter, sauf si tu sais exactement ce que ça fait."),
    "douteux": N("Vérifie d'où ça vient avant d'aller plus loin."),
    "probablement légitime": "",
}


def score(
    kind: str, subject: str, found: list[Finding], base: int, digest: str = ""
) -> Event:
    # Une même raison ne compte qu'une fois ; les plus graves d'abord.
    unique = sorted({reason: p for p, reason in found}.items(), key=lambda i: -i[1])
    trust = max(0, base - sum(penalty for _, penalty in unique))
    reasons = tuple(reason for reason, _ in unique) or (
        N("aucun signe suspect connu (ce n'est pas une garantie)"),
    )
    event = Event(
        next(_ids), datetime.now().strftime("%H:%M"), kind, subject, trust, reasons
    )
    return replace(event, advice=_ADVICE[event.level], digest=digest)


def analyse_command(command: str) -> Event:
    return score(N("commande"), command, check_text(command), 90)


def analyse_clipboard(text: str) -> Event:
    return score(N("presse-papier"), text, check_text(text), 90)


def analyse_file(path: Path) -> Event:
    path = path.absolute()
    before = rules.digest(path) if path.is_file() and not path.is_symlink() else ""
    # Un fichier venu d'ailleurs part avec moins de confiance.
    return score(N("fichier"), str(path), check_file(path), 80, digest=before)
