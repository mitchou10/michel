from dataclasses import dataclass

from michel.i18n import N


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
    pid: int = 0  # processus que l'utilisateur peut arrêter, sinon 0
    started: str = ""  # démarrage du processus, pour ne pas en viser un autre
    quarantined: str = ""  # emplacement en quarantaine, s'il y est

    @property
    def level(self) -> str:
        if self.trust >= 70:
            return N("probablement légitime")
        if self.trust >= 35:
            return N("douteux")
        return N("dangereux")
