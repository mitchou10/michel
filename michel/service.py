"""Appels à un service compatible OpenAI, avec les mêmes précautions pour tous."""

import itertools
import json
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.client import HTTPException
from urllib.parse import urlsplit

from michel import journal
from michel.i18n import t
from michel.redact import redact

MAX_RESPONSE = 1_000_000
MAX_SOUND = 40_000_000


class ServiceError(Exception):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status  # code HTTP, s'il y en a un


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # la clé suivrait la redirection vers un autre serveur


_opener = urllib.request.build_opener(_NoRedirect)


def host(address: str) -> str:
    try:
        return urlsplit(address).hostname or ""
    except ValueError:
        return ""


_calls = itertools.count(1)
# Une redirection, que Michel ne suit pas, ou une clé refusée.
_SUSPICIOUS = {*range(300, 400), 401, 403}


def _sent(path: str, body: bytes) -> dict:
    """Ce qui part, sans son contenu : l'usage, la taille, le modèle."""
    kind = {
        "audio/transcriptions": "voice",
        "speech-to-text": "voice",
        "audio/speech": "text-to-read",
    }.get(path, "text-to-read" if path.startswith("text-to-speech/") else "question")
    facts: dict = {"kind": kind, "size": len(body)}
    if kind == "question":
        if b'"image_url"' in body or b'"type": "image"' in body:
            facts["kind"] = "image"
        try:
            facts["model"] = json.loads(body).get("model")
        except (ValueError, AttributeError):
            pass
    return facts


@contextmanager
def reach(
    address: str,
    key: str,
    path: str,
    body: bytes | None = None,
    kind: str = "application/json",
    seconds: int = 45,
    own: dict[str, str] | None = None,
):
    """Appelle le service (POST avec `body`, GET sinon) et donne sa réponse à lire.

    `own` : les en-têtes d'un service qui n'attend pas la clé là où OpenAI la met.
    """
    facts = {"call": next(_calls), "address": address, "path": path}
    if body:  # avant l'envoi : un arrêt brutal ne doit pas le cacher
        facts |= _sent(path, body)
        journal.write("network", "sending", with_key=bool(key), **facts)
    start, status = time.monotonic(), 0
    problems: list[str] = []
    try:
        with _reach(address, key, path, body, kind, seconds, own) as response:
            status = response.status
            yield response
    except Exception as error:
        problems.append(str(error))
        status = getattr(error, "status", 0) or status
        raise
    finally:
        journal.write(
            "network",
            "failed" if problems else "done",
            security=status in _SUSPICIOUS or _refused() in problems,
            status=status,
            problem="".join(problems),
            seconds=round(time.monotonic() - start, 2),
            **facts,
        )


def _refused() -> str:
    return t("l'adresse du service doit commencer par https://")


@contextmanager
def _reach(
    address: str,
    key: str,
    path: str,
    body: bytes | None,
    kind: str,
    seconds: int,
    own: dict[str, str] | None,
):
    try:
        url = urlsplit(address)
        local = url.hostname in {"localhost", "127.0.0.1", "::1"}
    except ValueError as error:
        raise ServiceError(t("adresse du service invalide")) from error
    if not url.hostname or not (
        url.scheme == "https" or (url.scheme == "http" and local)
    ):
        raise ServiceError(_refused())
    headers = {"Content-Type": kind, "User-Agent": "michel"}
    if own is not None:
        headers.update(own)
    elif key:
        headers["Authorization"] = f"Bearer {key}"
    try:
        request = urllib.request.Request(
            f"{address.rstrip('/')}/{path}", data=body, headers=headers
        )
        with _opener.open(request, timeout=seconds) as response:
            yield response
    except urllib.error.HTTPError as error:
        raise ServiceError(_http_reason(error), error.code) from error
    except (OSError, ValueError, HTTPException) as error:
        reason = getattr(error, "reason", None) or t("réponse inattendue")
        raise ServiceError(
            t("service injoignable ou incompatible ({reason})", reason=reason)
        ) from error


def read_object(raw: bytes) -> dict:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ServiceError(t("service incompatible (réponse inattendue)"))
    return data


def _http_reason(error: urllib.error.HTTPError) -> str:
    known = {
        401: t("clé API refusée"),
        402: t("ce compte n'a pas de crédit chez ce service"),
        404: t("adresse ou modèle introuvable"),
    }
    if error.code in known:
        return known[error.code]
    try:
        data = json.loads(error.read(10_000))
        data = data[0] if isinstance(data, list) else data
        data = data.get("error", data)
        detail = data.get("message") or data.get("detail") or ""
    except (OSError, ValueError, LookupError, AttributeError):
        detail = ""
    reason = t("erreur {code} du service.", code=error.code)
    return f"{reason} {redact(str(detail))[:200]}".strip()
