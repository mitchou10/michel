"""Motifs en plusieurs morceaux, cherchés dans l'ordre sans jamais relire le texte.

Entre deux morceaux, « … » reste sur la même ligne, « ‹;&› » s'arrête aussi à ces
caractères, et « ¶ » va jusqu'à la fin du texte. Un seul motif avec `[^;]*` ferait la
même chose, mais prendrait des minutes sur un texte piégé.
"""

import re

_GAP = re.compile("(…|¶|‹[^›]*›)")


class Pattern:
    def __init__(self, source: str, flags: int = 0) -> None:
        pieces = _GAP.split(source)
        self.parts = [re.compile(part, flags) for part in pieces[::2]]
        self.stops = [_stop(gap) for gap in pieces[1::2]]

    def search(self, text: str) -> bool:
        first, *others = self.parts
        nexts: list[re.Match[str] | None] = [None] * len(others)
        ends = [-1] * len(others)
        start = 0
        while match := first.search(text, start):
            position = match.end()
            for i, part in enumerate(others):
                if ends[i] < position:
                    ends[i] = _end(self.stops[i], text, position)
                found = nexts[i]
                if found is None or found.start() < position:
                    found = nexts[i] = part.search(text, position)
                if found is None:
                    return False  # il n'y en a plus un seul dans la suite du texte
                if found.start() > ends[i]:
                    start = max(match.end(), ends[0])
                    break
                position = found.end()
            else:
                return True
        return False


def _stop(gap: str) -> re.Pattern[str] | None:
    if gap == "¶":
        return None
    return re.compile(rf"[\n{re.escape(gap[1:-1])}]")


def _end(stop: re.Pattern[str] | None, text: str, position: int) -> int:
    match = stop.search(text, position) if stop else None
    return match.start() if match else len(text)
