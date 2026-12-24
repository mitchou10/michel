"""Langue de l'interface.

Le texte français écrit dans le code sert de clé. Une autre langue est un seul fichier,
`locales/<code>.json`, détecté tout seul : voir locales/README.md.
"""

import json
import os
from datetime import date
from pathlib import Path
from typing import Any

LOCALES = Path(__file__).parent / "locales"
SOURCE = "fr"

# Ce qui dépend de la langue sans être un texte affiché. Un fichier peut tout redéfinir.
_FRENCH: dict[str, Any] = {
    "_name": "Français",
    "_decimal": ",",
    "_thousands": " ",
    "_day": "%d/%m",
    "_date": "%d/%m/%Y",
    "_prompt": "Réponds en français.",
    "_words": {},
    "_before": [],
    "_after": [],
    "_yes": ["oui", "ok", "d'accord", "autoriser"],
    "_no": ["non", "refuser"],
}
_table: dict[str, Any] = dict(_FRENCH)


def N(text: str) -> str:
    """Signale un texte à traduire plus tard, quand il sera affiché avec `t`."""
    return text


def t(text: str, **values: object) -> str:
    """Traduit `text`, puis y place les valeurs : t("{n} jours", n=3)."""
    translated = _table.get(text) or text
    if not values:
        return translated
    try:
        return translated.format(**values)
    except (LookupError, ValueError):  # traduction mal écrite
        return text.format(**values)


def _read(code: str) -> dict:
    try:
        data = json.loads((LOCALES / f"{code}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if v} if isinstance(data, dict) else {}


def available() -> dict[str, str]:
    """Langues proposées : code -> nom."""
    found = {SOURCE: _FRENCH["_name"]}
    for path in sorted(LOCALES.glob("*.json")):
        found[path.stem] = str(_read(path.stem).get("_name", path.stem))
    return found


def system_language() -> str:
    names = (os.environ.get(key) for key in ("LC_ALL", "LC_MESSAGES", "LANG"))
    code = next((name for name in names if name), "")[:2].lower()
    known = available()
    return code if code in known else ("en" if "en" in known else SOURCE)


def set_language(code: str = "") -> str:
    """Choisit la langue. Vide ou inconnue : celle du système."""
    global _table
    if code not in available():
        code = system_language()
    if code == SOURCE:
        _table = dict(_FRENCH)
    else:
        # Un texte pas encore traduit s'affiche en anglais, sinon en français.
        _table = {**_FRENCH, **_read("en"), **_read(code)}
    return code


def meta(key: str) -> Any:
    return _table[key]


def number(value: float, digits: int = 0, trim: bool = False) -> str:
    text = f"{value:,.{digits}f}"
    if trim and "." in text:
        text = text.rstrip("0").rstrip(".")
    whole, _, rest = text.partition(".")
    whole = whole.replace(",", _table["_thousands"])
    return whole + (_table["_decimal"] + rest if rest else "")


def day(value: date, year: bool = False) -> str:
    return value.strftime(_table["_date" if year else "_day"])
