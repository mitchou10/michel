# Ce qui dépend du système

Le reste de Michel est commun à tous les systèmes. Il passe par `system()`, qui renvoie la bonne
classe. Aucun autre fichier ne regarde sur quel système il tourne.

| Fichier | Rôle |
|---|---|
| [base.py](base.py) | l'interface commune ; par défaut, rien n'est disponible |
| [posix.py](posix.py) | ce que Linux et macOS partagent : `bash`, signaux, ouverture prudente d'un fichier |
| [linux](linux) | Ubuntu et GNOME : processus, paquets, téléchargements, trousseau, capture d'écran, micro, raccourcis, alertes, lanceur, voix |
| [macos](macos) | macOS : processus, signatures, téléchargements, Trousseau, alertes, capture d'écran, micro, voix |
| [windows](windows) | Windows : processus, signatures, commandes PowerShell, quarantaine, clé, capture d'écran, micro, voix, alertes, menu Démarrer |

## Ce qui marche

| | Linux | macOS | Windows |
|---|---|---|---|
| Règles sur une commande, un fichier, une copie | oui | oui | écrit |
| Origine d'un programme | oui | écrit | écrit |
| Processus en cours | oui | écrit | écrit |
| Site d'un téléchargement | oui | écrit | écrit |
| Lancer une commande, mettre un fichier en quarantaine | oui | écrit | écrit |
| Lecture d'un fichier par l'IA | oui | écrit | écrit |
| Clés API dans le trousseau | oui | écrit | écrit |
| Lancement avec la session | oui | écrit | écrit |
| Raccourcis clavier | oui | écrit | écrit |
| Alertes, surveillance des copies | oui | écrit | écrit |
| Capture d'écran | oui | écrit | écrit |
| Micro, pour dicter dans la barre | oui | écrit | écrit |
| Lecture à voix haute | oui | écrit | écrit |
| Dans la liste des applications | oui | à la main | écrit |

> [!WARNING]
> « Écrit » : le code et ses tests existent, mais il faut encore essayer Michel sur un vrai Mac ou
> un vrai PC Windows. D'ici là, il affiche un avertissement. Voir l'application et la liste
> d'essais pour [Mac](../../packaging/macos/README.md) et pour
> [Windows](../../packaging/windows/README.md). Une fois l'essai réussi, mettre `tried = True` dans
> [macos](macos/__init__.py) ou [windows](windows/__init__.py).

macOS et Windows ne sont pas encore pris en charge : l'interface s'y ouvre dans la CI, mais personne
ne s'en est servi.

## Commandes sur Windows

Une commande autorisée est toujours lancée par le PowerShell livré avec Windows, à son chemin
fixe : ce que Michel a jugé est exactement ce qui tourne. Pour une commande propre à `cmd`,
écrire `cmd /c "…"`. La protection de PowerShell contre les scripts inconnus reste active. Au
bout de 5 minutes, la commande et tout ce qu'elle a lancé sont arrêtés.

Pour savoir quels programmes elle lancerait, PowerShell découpe lui-même la commande, sans rien
exécuter. Si une commande en lance une autre (`Start-Process`, `cmd /c`, `python x.py`…), ou si un
nom n'est connu qu'à l'exécution, elle reste « inconnue ».

## Quarantaine sur Windows

Retirer un droit ne suffit pas pour empêcher un fichier d'être lancé. Michel garde donc une copie
dont chaque octet est inversé, puis supprime l'original : seul Michel sait le remettre en état. Au
retour, le fichier porte la marque des téléchargements, et Windows prévient avant de le lancer. Un
fichier ouvert par un autre programme reste en place.

## Origine d'un programme sur Windows

| Ce que Michel trouve | Score maximal |
|---|---|
| livré avec Windows, signé par Microsoft | 100 |
| signature valide d'un autre auteur, ou d'un autre logiciel de Microsoft | 75 |
| signature absente ou abîmée | 60, inconnu |

PowerShell relit le fichier sans l'exécuter, et connaît aussi les fichiers de Windows signés dans
un catalogue. Une signature dit qui a fait un programme, pas qu'il est sans danger. Michel ne
vérifie pas si elle a été révoquée : il faudrait Internet.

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

## Pourquoi GTK partout

Décision de décembre 2026 : garder GTK 4 et libadwaita sur les trois systèmes, avec une seule
interface. L'essai a été fait sur les machines de GitHub, sans vrai écran ni carte graphique.

| | macOS 15 | Windows Server 2025 |
|---|---|---|
| GTK et libadwaita viennent de | Homebrew | MSYS2 |
| Barre et fenêtre | s'affichent | s'affichent |
| Mode de dessin par défaut | fenêtre noire, première réponse en 14 s | GTK a choisi Cairo de lui-même |
| Mode Cairo (`GSK_RENDERER=cairo`) | s'affiche, réponse en 0,1 s | s'affiche, réponse en 0,1 s |
| Défaut vu | le haut de certains textes est un peu coupé | aucun |

- **Pour** : une seule interface à écrire, à traduire et à sécuriser. L'accord de l'utilisateur est
  demandé par le même code partout.
- **Contre** : GTK doit être livré avec l'application (33 Mo pour le `.dmg`), et elle ne ressemble pas
  tout à fait aux autres applications du système.
- **À retenir** : lancer Michel avec Cairo partout, comme sous Linux.
- **À revoir** si un essai sur une vraie machine montre un problème grave : saisie, accessibilité,
  écrans très fins, raccourcis. Aucune autre bibliothèque n'a été essayée.

Les workflows « macOS app » et « Windows preview » refont ces images, à la demande.

## Règles à respecter

- **Jamais un meilleur score.** Ce qu'un système ne sait pas vérifier est « inconnu ».
- **Le dire.** Une fonction absente lève `Unsupported`, avec un message clair pour l'utilisateur.
- **Ne rien faire à moitié.** Si un fichier ne peut pas être isolé sans risque, il reste en place.
- **L'accord reste commun.** `start` et `stop` ne sont appelés que par `Gate`, dans
  [actions.py](../actions.py), après un oui de l'utilisateur.
- **Une seule interface.** Un système apporte des données, pas sa propre fenêtre.

## Ajouter une fonction à un système

1. Redéfinir la méthode de `System` dans la classe du système, et mettre à jour le tableau.
2. Placer les règles propres à ce système dans leur groupe, dans [rules.py](../rules.py), ou dans
   [windows_rules.py](../windows_rules.py) pour PowerShell et `cmd`.
3. Ajouter les tests, puis lancer la CI à la main sur la branche : onglet Actions, « CI »,
   « Run workflow ». Elle essaie aussi macOS et Windows, ce qu'une PR vers `dev` ne fait pas.
