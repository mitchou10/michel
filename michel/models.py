from dataclasses import dataclass

from michel.i18n import N

# Points retirés par un signe, du plus léger au plus grave.
LOW, MEDIUM, HIGH, CRITICAL = 10, 35, 65, 90
SAFE_TRUST = 70
UNKNOWN_TRUST = 60  # score maximal sans preuve d'origine


@dataclass(frozen=True)
class Spent:
    """Ce qu'a consommé une réponse de l'IA."""

    model: str
    sent: int = 0  # tokens ; 0 et 0 si le service n'a pas donné le compte
    received: int = 0
    cost: float | None = None  # dollars
    seconds: float = 0.0


@dataclass(frozen=True)
class Event:
    id: int
    time: str
    kind: str  # commande, téléchargement, presse-papier, processus
    subject: str
    trust: int  # 0 = malveillant, 100 = sûr
    reasons: tuple[str, ...] = ()
    advice: str = ""
    digest: str = ""  # empreinte du fichier au moment de l'analyse
    opinion: str = ""  # avis du LLM
    spent: Spent | None = None  # ce que cet avis a consommé
    rules_trust: int | None = None  # score des règles seules, si le LLM l'a changé
    ai_trust: int | None = None  # note donnée par l'IA, avant les limites de Michel
    pid: int = 0  # processus que l'utilisateur peut arrêter, sinon 0
    started: str = ""  # démarrage du processus, pour ne pas en viser un autre
    origin: str = ""  # d'où vient le programme, en toutes lettres
    unknown: bool = False  # pas douteux, mais aucune preuve d'origine
    cap: int = 100  # score maximal que permet cette origine
    inside: str = ""  # fichier en cause, dans une archive
    site: str = ""  # d'où il a été téléchargé, si le navigateur l'a noté
    quarantined: str = ""  # emplacement en quarantaine, s'il y est

    @property
    def level(self) -> str:
        if self.unknown and self.trust >= UNKNOWN_TRUST:
            return N("inconnu")
        if self.trust >= SAFE_TRUST:
            return N("probablement légitime")
        if self.trust >= 35:
            return N("douteux")
        return N("dangereux")


@dataclass(frozen=True)
class Alert:
    title: str
    body: str
    action: str
    dangerous: bool
