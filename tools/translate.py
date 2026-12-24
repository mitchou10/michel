"""Prépare et contrôle les langues de michel/locales.

python3 tools/translate.py es    crée ou complète es.json
python3 tools/translate.py       contrôle toutes les langues
"""

import ast
import json
import re
import string
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from michel.i18n import LOCALES  # noqa: E402

# Laissés vides, ces réglages prennent leur valeur anglaise.
_META = {
    "_name": "",
    "_decimal": "",
    "_thousands": "",
    "_day": "",
    "_date": "",
    "_prompt": "",
    "_words": {},
    "_before": [],
    "_after": [],
    "_yes": [],
    "_no": [],
}


def texts() -> list[str]:
    """Tous les textes marqués par t(…) ou N(…), dans l'ordre du code."""
    found = {}
    for path in sorted((ROOT / "michel").rglob("*.py")):
        calls = [
            node
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"t", "N"}
            and node.args
        ]
        for call in sorted(calls, key=lambda c: (c.lineno, c.col_offset)):
            text = call.args[0]
            if isinstance(text, ast.Constant) and isinstance(text.value, str):
                found[text.value] = None
    return list(found)


def fields(text: str) -> set[str]:
    """Valeurs à placer : « {n} jours » -> {"n"}."""
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def problems(data: dict) -> list[str]:
    wanted = texts()
    found = [f"manque : {text}" for text in wanted if not data.get(text)]
    known = {*wanted, *_META}
    found += [f"inutile : {text}" for text in data if text not in known]
    for text in wanted:
        try:
            same = not data.get(text) or fields(data[text]) == fields(text)
        except ValueError:
            same = False
        if not same:
            found.append(f"valeurs entre accolades différentes : {text}")
    return found


def update(path: Path) -> None:
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    new = {key: old.get(key) or empty for key, empty in _META.items()}
    new |= {text: old.get(text, "") for text in texts()}
    path.write_text(
        json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main(arguments: list[str]) -> int:
    if arguments:
        code = arguments[0]
        if not re.fullmatch(r"[a-z]{2}", code) or code == "fr":
            print("Donne un code de deux lettres, comme es ou de (fr est la source).")
            return 2
        path = LOCALES / f"{code}.json"
        update(path)
        left = len(problems(json.loads(path.read_text(encoding="utf-8"))))
        print(f"{path.relative_to(ROOT)} : {left} textes à traduire ou à corriger")
        return 0
    failed = False
    for path in sorted(LOCALES.glob("*.json")):
        found = problems(json.loads(path.read_text(encoding="utf-8")))
        failed = failed or bool(found)
        print(f"{path.name} : {len(found)} problème(s)", *found, sep="\n  ")
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
