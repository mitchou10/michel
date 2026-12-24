# Ce qui dépend du système

Le reste de Michel est commun à tous les systèmes. Il passe par `system()`, qui renvoie la bonne
classe. Aucun autre fichier ne regarde sur quel système il tourne.

| Fichier | Rôle |
|---|---|
| [base.py](base.py) | l'interface commune ; par défaut, rien n'est disponible |
| [posix.py](posix.py) | ce que Linux et macOS partagent : `bash`, signaux, ouverture prudente d'un fichier |
| [linux](linux) | Ubuntu et GNOME : processus, paquets, téléchargements, trousseau, capture d'écran, raccourcis, lanceur |
| [macos.py](macos.py) | dossiers de macOS |
| [windows.py](windows.py) | dossiers de Windows |

## Ce qui marche

| | Linux | macOS | Windows |
|---|---|---|---|
| Règles sur une commande, un fichier, une copie | oui | oui | en partie |
| Origine d'un programme | oui | non | non |
| Processus en cours | oui | non | non |
| Site d'un téléchargement | oui | non | non |
| Lancer une commande, mettre un fichier en quarantaine | oui | pas encore essayé | non |
| Lecture d'un fichier par l'IA | oui | non | non |
| Capture d'écran | oui | non | non |
| Clé API dans le trousseau | oui | non | non |
| Lancement avec la session, raccourcis, lanceur | oui | non | non |

macOS et Windows ne sont pas encore proposés : la fenêtre n'y a jamais été ouverte.

## Règles à respecter

- **Jamais un meilleur score.** Ce qu'un système ne sait pas vérifier est « inconnu ».
- **Le dire.** Une fonction absente lève `Unsupported`, avec un message clair pour l'utilisateur.
- **Ne rien faire à moitié.** Si un fichier ne peut pas être isolé sans risque, il reste en place.
- **L'accord reste commun.** `start` et `stop` ne sont appelés que par `Gate`, dans
  [actions.py](../actions.py), après un oui de l'utilisateur.
- **Une seule interface.** Un système apporte des données, pas sa propre fenêtre.

## Ajouter une fonction à un système

1. Redéfinir la méthode de `System` dans la classe du système, et mettre à jour le tableau.
2. Placer les règles propres à ce système dans leur groupe, dans [rules.py](../rules.py).
3. Ajouter les tests, puis lancer la CI à la main sur la branche : onglet Actions, « CI »,
   « Run workflow ». Elle essaie aussi macOS et Windows, ce qu'une PR vers `dev` ne fait pas.
