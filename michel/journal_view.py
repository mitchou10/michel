"""Les entrées du journal, en mots simples. Sans GTK.

Le journal a pu être modifié : une valeur peut avoir n'importe quel type.
"""

import json
from collections.abc import Callable
from datetime import date, datetime

from michel import i18n
from michel.actions import LABELS
from michel.i18n import N, number, t
from michel.render import clean
from michel.settings import CLIPBOARD

SECURITY, ALL = "security", "all"
SHOWN = {
    SECURITY: N("À regarder d'abord"),
    ALL: N("Tout"),
    "analysis": N("Analyses"),
    "consent": N("Accords et refus"),
    "action": N("Actions"),
    "network": N("Envois et réponses"),
    "file": N("Fichiers demandés par l'IA"),
    "alert": N("Alertes"),
    "settings": N("Réglages"),
    "app": N("Michel"),
}
_TITLES = {
    ("analysis", "checked"): N("Élément vérifié"),
    ("analysis", "ai-opinion"): N("Avis de l'IA"),
    ("analysis", "ai-command-dropped"): N("Commande de l'IA écartée"),
    ("consent", "yes"): N("Accord donné"),
    ("consent", "no"): N("Refus"),
    ("consent", "closed"): N("Demande fermée sans réponse"),
    ("consent", "other"): N("Autre choix"),
    ("action", "blocked"): N("Action bloquée, faute d'accord"),
    ("action", "started"): N("Action commencée"),
    ("action", "done"): N("Action terminée"),
    ("action", "failed"): N("Action échouée"),
    ("network", "sending"): N("Envoi à un service"),
    ("network", "done"): N("Réponse d'un service"),
    ("network", "failed"): N("Échec avec un service"),
    ("file", "read-for-ai"): N("Fichier lu pour l'IA"),
    ("file", "refused-to-ai"): N("Fichier refusé à l'IA"),
    ("alert", "shown"): N("Alerte montrée"),
    ("alert", "opened"): N("Alerte ouverte"),
    ("settings", "key-added"): N("Clé API ajoutée"),
    ("settings", "key-deleted"): N("Clé API supprimée"),
    ("app", "started"): N("Michel démarre"),
    ("app", "stopped"): N("Michel s'arrête"),
    ("app", "updated"): N("Michel a changé de version"),
    ("app", "error"): N("Erreur imprévue"),
    ("app", "log-shortened"): N("Anciennes entrées retirées"),
    ("app", "log-deleted"): N("Journal supprimé"),
    ("app", "log-exported"): N("Journal exporté"),
}
_SETTINGS = {
    "enabled": N("Utiliser l'IA"),
    "base_url": N("Adresse de l'IA"),
    "model": N("Modèle"),
    "analysis_prompt": N("Prompt d'analyse"),
    "chat_prompt": N("Prompt de conversation"),
    "language": N("Langue"),
    "keep_chats": N("Garder les conversations"),
    "clipboard": N("Quand je copie une commande ou un lien"),
    "watch_processes": N("Alerter si un processus est suspect"),
    "watch_downloads": N("Alerter si un téléchargement est suspect"),
    "voice_enabled": N("Utiliser la reconnaissance vocale"),
    "voice_url": N("Adresse de la reconnaissance vocale"),
    "voice_agreed": N("Accord pour envoyer ta voix"),
    "speech_enabled": N("Lire les réponses à voix haute"),
    "speech_url": N("Adresse de la lecture à voix haute"),
    "speech_agreed": N("Accord pour envoyer le texte à lire"),
    "journal_enabled": N("Garder un journal"),
    "journal_days": N("Durée du journal"),
    "journal_size": N("Taille maximale du journal"),
    "journal_detailed_until": N("Garder aussi le contenu, jusqu'à"),
}
_FACTS = {
    "question": N("Question"),
    "target": N("Cible"),
    "action": N("Action"),
    "how": N("Façon de répondre"),
    "choice": N("Bouton choisi"),
    "for_session": N("Pour toute la session"),
    "allowed": N("Accord valable"),
    "by_ai": N("Proposé par l'IA"),
    "kind": N("Sorte"),
    "verdict": N("Verdict"),
    "score": N("Score"),
    "rules_score": N("Score des règles seules"),
    "ai_score": N("Note donnée par l'IA"),
    "limited": N("Note limitée par Michel"),
    "reasons": N("Raisons"),
    "origin": N("Origine"),
    "site": N("Téléchargé depuis"),
    "digest": N("Empreinte du fichier"),
    "pid": N("Numéro du processus"),
    "result": N("Résultat"),
    "service": N("Service"),
    "address": N("Adresse"),
    "model": N("Modèle"),
    "path": N("Chemin"),
    "with_key": N("Avec ta clé API"),
    "size": N("Taille envoyée, en octets"),
    "status": N("Code de réponse"),
    "problem": N("Problème"),
    "seconds": N("Durée, en secondes"),
    "title": N("Titre"),
    "before": N("Avant"),
    "after": N("Après"),
    "place": N("Clé de"),
    "error": N("Erreur"),
    "places": N("Endroits du code"),
    "length": N("Longueur du texte privé"),
    "content": N("Contenu"),
    "entries": N("Nombre d'entrées"),
    "since": N("Depuis"),
    "files": N("Fichiers"),
    "version": N("Version de Michel"),
    "system": N("Système"),
    "session": N("Session"),
    "n": N("Numéro"),
    "hash": N("Empreinte de l'entrée"),
}
_HIDDEN = {"when", "type", "what", "security", "previous", "item", "call", "last"}
_NOISE = {*_HIDDEN, "hash", "session", "n"}  # un nombre cherché s'y trouverait souvent
_WORDS = {
    "how": {
        "click": N("cliquée"),
        "typed": N("écrite"),
        "session": N("accord déjà donné pour la session"),
    },
    "allowed": {"once": N("une fois"), "session": N("pour toute la session")},
    "kind": {
        "question": N("question"),
        "image": N("image"),
        "voice": N("voix"),
        "text-to-read": N("texte à lire"),
    },
    "action": LABELS,
}


def moment(entry: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(str(entry.get("when")))
    except ValueError:
        return None


def day(entry: dict) -> str:
    when = moment(entry)
    if not when:
        return t("Date illisible")
    if when.date() == date.today():
        return t("Aujourd'hui")
    return i18n.day(when.date(), year=True)


def _word(name: str, value: object) -> str:
    """Une valeur, traduite si Michel la connaît."""
    if value is None or value == "":
        return "–"
    if isinstance(value, bool):
        return t("Oui") if value else t("Non")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return number(value, 2, trim=True)
    if isinstance(value, list):
        return "\n".join(_word(name, item) for item in value)
    if isinstance(value, dict):
        return clean(json.dumps(value, ensure_ascii=False))
    text = str(value)
    if name in {"verdict", "reasons", "kind", "result"} or name in _WORDS:
        text = t(_WORDS.get(name, {}).get(text, text))
    return clean(text)


def _changed(name: str, value: object) -> str:
    """La valeur d'un réglage."""
    if name == "journal_detailed_until" and isinstance(value, int | float):
        try:
            until = datetime.fromtimestamp(value)
        except (OverflowError, OSError, ValueError):
            return str(value)
        return f"{i18n.day(until, year=True)} {until:%H:%M}" if value else t("Non")
    if name == "clipboard" and value in list(CLIPBOARD):
        return t(CLIPBOARD[str(value)])
    return _word("", value)


def title(entry: dict) -> str:
    kind, what = str(entry.get("type")), str(entry.get("what"))
    known = _TITLES.get((kind, what))
    if known:
        return t(known)
    if kind == "settings":
        name = clean(t(_SETTINGS.get(what, what)))
        return t("Réglage changé : {name}", name=name)
    return clean(f"{kind} · {what}")


def summary(entry: dict) -> str:
    """Une ligne : le verdict s'il y en a un, puis ce qui était visé."""
    if entry.get("type") == "settings" and "after" in entry:
        what = str(entry.get("what"))
        old, new = (_changed(what, entry.get(name)) for name in ("before", "after"))
        return " ".join(f"{old} → {new}".split())
    parts = []
    if "verdict" in entry:
        parts.append(_word("verdict", entry["verdict"]))
    if entry.get("type") == "action" and "action" in entry:
        parts.append(_word("action", entry["action"]))
    for name in ("target", "path", "address", "result", "question", "error", "place"):
        if entry.get(name) not in (None, ""):
            parts.append(_word(name, entry[name]))
            break
    return " · ".join(" ".join(part.split()) for part in parts)[:300]


def facts(entry: dict, skipped: set[str] = _HIDDEN) -> list[tuple[str, str]]:
    """Tout ce que porte l'entrée, dans un ordre fixe."""
    found = []
    when = moment(entry)
    if when:
        date_text = f"{i18n.day(when.date(), year=True)} {when:%H:%M:%S %z}"
        found.append((t("Date"), date_text))
    setting = str(entry.get("what")) if entry.get("type") == "settings" else ""
    names = [name for name in _FACTS if name in entry and name not in skipped]
    # Un nom inconnu vient d'une autre version, ou d'une ligne modifiée.
    names += [name for name in entry if name not in _FACTS and name not in skipped]
    for name in names:
        if setting and name in {"before", "after"}:
            value = _changed(setting, entry[name])
        else:
            value = _word(name, entry[name])
        found.append((clean(t(_FACTS.get(name, name))), value))
    return found


def wanted(shown: str, text: str = "") -> Callable[[dict], bool]:
    """Le filtre de la page. Tous les mots cherchés doivent être présents."""
    words = text.casefold().split()

    def matches(entry: dict) -> bool:
        if shown == SECURITY:
            if entry.get("security") is not True:
                return False
        elif shown not in (ALL, entry.get("type")):
            return False
        if not words:
            return True
        told = facts(entry, _NOISE)
        lines = [title(entry), summary(entry), *(value for _, value in told)]
        full = "\n".join(lines).casefold()
        return all(word in full for word in words)

    return matches
