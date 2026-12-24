from dataclasses import dataclass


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
    quarantined: str = ""  # emplacement en quarantaine, s'il y est

    @property
    def level(self) -> str:
        if self.trust >= 70:
            return "probablement légitime"
        if self.trust >= 35:
            return "douteux"
        return "dangereux"
