"""Masque les secrets avant tout envoi. Filet par motifs : il peut en manquer."""

import re

MASK = "[SECRET]"
# Des répétitions bornées : un très long mot ne doit pas bloquer Michel.
_PATTERNS = [
    (
        r"(?s)-----BEGIN [A-Z ]*PRIVATE KEY-----"
        r".*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
        MASK,
    ),
    (r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", MASK),
    (r"\b(?:gh[pousr]_|github_pat_|glpat-|xox[abprs]-|sk-|gsk_|AIza)[\w-]{16,}", MASK),
    (r"\beyJ[\w-]+\.[\w-]+\.[\w-]+", MASK),
    (r"(?i)\b(bearer|basic|token)\s+[\w.~+/=-]{16,}", rf"\1 {MASK}"),
    (
        r"(?i)(?<![\w-])"
        r"([\w-]*(?:password|passwd|pwd|mot de passe|secret|token|api[_-]?key)"
        r"[\w-]{0,100}[\"']?\s{0,100}[=:]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s&;|]+)",
        rf"\1{MASK}",
    ),
    (r"(?i)(--(?:password|token|secret|api-key)\s+)\S+", rf"\1{MASK}"),
    (r"(\b[a-z][a-z0-9+.-]{0,30}://[^/\s:@]*:)[^@\s/]+@", rf"\1{MASK}@"),
    (r"(\s(?:-u|--user)\s+[\w.@-]+:)\S+", rf"\1{MASK}"),
    (r"(\bsshpass\s+-p\s*)\S+", rf"\1{MASK}"),
]
_COMPILED = [(re.compile(pattern), new) for pattern, new in _PATTERNS]


def redact(text: str) -> str:
    for pattern, new in _COMPILED:
        text = pattern.sub(new, text)
    return text


def looks_like_password(text: str, kinds: int = 3) -> bool:
    """Un mot isolé mêlant plusieurs sortes de caractères."""
    value = text.strip()
    if not 8 <= len(value) <= 128 or re.search(r"\s", value):
        return False
    if re.match(r"https?://|~?/|\./", value):
        return False
    patterns = (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]")
    return sum(bool(re.search(kind, value)) for kind in patterns) >= kinds
