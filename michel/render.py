"""Rendu terminal."""

import shutil
import textwrap
import unicodedata

from michel.models import Event

_STYLES = {
    "probablement légitime": "32",
    "inconnu": "36",
    "douteux": "33",
    "dangereux": "31",
}
_MARKS = {
    "probablement légitime": "✔",
    "inconnu": "·",
    "douteux": "?",
    "dangereux": "✖",
}


def clean(text: str) -> str:
    """Neutralise les caractères de contrôle et invisibles.

    Le contenu analysé est hostile : il ne doit pas pouvoir réécrire l'écran.
    """
    return "".join(
        c if c in "\n\t" or unicodedata.category(c)[0] != "C" else "�" for c in text
    )


def _paint(text: str, style: str, color: bool) -> str:
    return f"\033[{style}m{text}\033[0m" if color else text


def _width() -> int:
    return min(shutil.get_terminal_size((80, 24)).columns, 90)


def gauge(trust: int, color: bool = False) -> str:
    filled = round(trust / 5)
    event_style = "32" if trust >= 70 else "33" if trust >= 35 else "31"
    return _paint("█" * filled, event_style, color) + "░" * (20 - filled)


def detail(event: Event, color: bool = False) -> str:
    style = _STYLES[event.level]
    width = _width()
    badge = f"{_MARKS[event.level]} {event.level.upper()}"
    lines = [
        _paint(badge, f"1;{style}", color) + f"  · {event.kind} #{event.id}"
        f" · {event.time}",
        "",
        f"Confiance  {gauge(event.trust, color)}  {event.trust}/100",
        "",
    ]
    for line in clean(event.subject).splitlines() or [""]:
        for part in textwrap.wrap(line, width - 4) or [""]:
            lines.append(_paint("  │ ", "2", color) + part)
    if event.reasons:
        lines += ["", _paint("Pourquoi", "1", color)]
        for reason in event.reasons:
            lines += textwrap.wrap(
                clean(reason),
                width,
                initial_indent="  • ",
                subsequent_indent="    ",
            )
    if event.advice:
        lines += ["", _paint("Conseil", "1", color)]
        lines += textwrap.wrap(
            clean(event.advice), width, initial_indent="  ", subsequent_indent="  "
        )
    return "\n".join(lines)


def listing(events: list[Event], color: bool = False) -> str:
    width = _width()
    rows = []
    for event in events:
        head = (
            f"{event.id:>3}  {event.time}  {event.kind:<15} {event.trust:>3}/100 "
            f"{_MARKS[event.level]}  "
        )
        subject = " ".join(clean(event.subject).split())
        room = max(10, width - len(head))
        if len(subject) > room:
            subject = subject[: room - 1] + "…"
        rows.append(_paint(head, _STYLES[event.level], color) + subject)
    return "\n".join(rows)
