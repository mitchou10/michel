# Ce qui dépend du système

Le reste de Michel est commun à tous les systèmes. Il passe par `system()`, qui renvoie la bonne
classe. Aucun autre fichier ne regarde sur quel système il tourne.

| Fichier | Rôle |
|---|---|
| [base.py](base.py) | l'interface commune ; par défaut, rien n'est disponible |
| [posix.py](posix.py) | ce que Linux et macOS partagent : `bash`, signaux, ouverture prudente d'un fichier |
| [linux](linux) | Ubuntu et GNOME : processus, paquets, téléchargements, trousseau, capture d'écran, raccourcis, lanceur |
| [macos](macos) | macOS : processus, signatures, téléchargements, Trousseau, lancement avec la session |
| [windows.py](windows.py) | dossiers de Windows |

## Ce qui marche

| | Linux | macOS | Windows |
|---|---|---|---|
| Règles sur une commande, un fichier, une copie | oui | oui | en partie |
| Origine d'un programme | oui | écrit | non |
| Processus en cours | oui | écrit | non |
| Site d'un téléchargement | oui | écrit | non |
| Lancer une commande, mettre un fichier en quarantaine | oui | écrit | non |
| Lecture d'un fichier par l'IA | oui | écrit | non |
| Clé API dans le trousseau | oui | écrit | non |
| Lancement avec la session | oui | écrit | non |
| Raccourcis clavier | oui | écrit | non |
| Capture d'écran, lanceur | oui | non | non |

> [!WARNING]
> « Écrit » : le code et ses tests existent, mais il faut encore essayer Michel sur un vrai Mac.
> D'ici là, il affiche un avertissement. Voir
> [l'application et la liste d'essais](../../packaging/macos/README.md). Une fois l'essai réussi, mettre `tried = True` dans
> [macos](macos/__init__.py).

macOS et Windows ne sont pas encore proposés : la fenêtre n'y a jamais été ouverte.

## Origine d'un programme sur macOS

| Ce que Michel trouve | Score maximal |
|---|---|
| livré avec macOS, sur son volume protégé, ou signé par Apple | 100 |
| signé par l'App Store ou par un développeur identifié | 75 |
| installé par un administrateur, sans signature | 75 |
| Homebrew : tout programme lancé par toi peut modifier ce dossier | 60, inconnu |
| signature absente, abîmée ou faite chez soi | 60, inconnu |

Une signature dit qui a fait un programme, pas qu'il est sans danger. Michel ne vérifie ni l'examen
par Apple (« notarisation ») ni la révocation : il faudrait aller sur Internet.

Michel ne propose jamais de retirer la quarantaine de macOS ni de désactiver Gatekeeper.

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
