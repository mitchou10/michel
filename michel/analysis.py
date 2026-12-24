"""Transforme les constats des règles en événement noté."""

import itertools
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from michel import origin, rules
from michel.i18n import N
from michel.models import SAFE_TRUST, Event
from michel.rules import Finding, check_file, check_text

_ids = itertools.count(1)
_ADVICE = {
    "dangereux": N("À éviter, sauf si tu sais exactement ce que ça fait."),
    "douteux": N("Vérifie d'où ça vient avant d'aller plus loin."),
    "inconnu": N("Rien de grave, mais vérifie d'où ça vient avant de t'y fier."),
    "probablement légitime": "",
}


def advised(event: Event) -> Event:
    """Accorde le conseil au verdict."""
    return replace(event, advice=_ADVICE[event.level])


def score(
    kind: str,
    subject: str,
    found: list[Finding],
    base: int,
    digest: str = "",
    source: origin.Origin | None = None,
) -> Event:
    if source and source.kind == "changed":
        found = [*found, (rules.HIGH, N("ne correspond plus à son paquet d'origine"))]
    # Une même raison ne compte qu'une fois ; les plus graves d'abord.
    unique = sorted({reason: p for p, reason in found}.items(), key=lambda i: -i[1])
    trust = max(0, base - sum(penalty for _, penalty in unique))
    reasons = tuple(reason for reason, _ in unique)
    unknown = source is not None and source.unknown
    # Douteux à cause de ses signes ; inconnu s'il ne manque qu'une preuve d'origine.
    doubtful = trust < SAFE_TRUST
    if source:
        trust = min(trust, source.cap)
    if unknown:
        lonely = N("aucun signe suspect connu, mais origine inconnue")
        reasons = (*reasons, N("origine inconnue")) if reasons else (lonely,)
    elif not reasons:
        reasons = (N("aucun signe suspect connu (ce n'est pas une garantie)"),)
    event = Event(
        next(_ids), datetime.now().strftime("%H:%M"), kind, subject, trust, reasons
    )
    event = replace(
        event,
        digest=digest,
        origin=str(source) if source else "",
        cap=source.cap if source else 100,
        unknown=unknown and not doubtful,
    )
    return advised(event)


def analyse_command(command: str) -> Event:
    return score(
        N("commande"),
        command,
        check_text(command),
        90,
        source=origin.of_command(command),
    )


def analyse_clipboard(text: str) -> Event:
    return score(
        N("presse-papier"), text, check_text(text), 90, source=origin.of_command(text)
    )


def analyse_file(path: Path) -> Event:
    path = path.absolute()
    before = rules.digest(path) if path.is_file() and not path.is_symlink() else ""
    source = origin.find([str(path)])[str(path)]
    # Un fichier venu d'ailleurs part avec moins de confiance.
    return score(N("fichier"), str(path), check_file(path), 80, before, source)
