# Michel

Assistant local pour Linux qui juge la légitimité des commandes, téléchargements et
contenus du presse-papier, avec un score de confiance.

**[Tutoriel avec captures d'écran](docs/README.md)**

![La barre d'assistance](docs/images/02-barre-danger.png)

## Ce qui marche

- Vérifier à la demande une commande, un fichier ou le presse-papier, par des règles
  locales et en cherchant [d'où vient le programme](docs/verdict/README.md). Rien n'est envoyé sur le réseau tant que l'IA n'est pas activée.
- Regarder dans les [archives et les paquets](docs/fichiers/README.md), et alerter si un
  téléchargement est suspect.
- Analyser les processus en cours, avec leur origine et leurs connexions, être
  [alerté](docs/processus/README.md#être-alerté) si l'un est suspect, et en arrêter un.
- Agir : exécuter la commande, mettre un fichier en quarantaine ou le restaurer,
  vider le presse-papier.

Un score élevé veut dire « aucun signe suspect connu », pas « sûr ».

## Barre d'assistance

`make bar` ouvre une petite barre : colle une commande, un chemin de fichier, ou écris
« presse-papier », « historique » ou « aide ». Elle reste ouverte jusqu'à Échap ou la croix, et
Michel reste en arrière-plan (environ 35 Mo, aucune activité au repos).

`make bar-install` ajoute les raccourcis Super+J (la barre) et Super+Maj+J ([analyser ta dernière
copie](docs/presse-papier/README.md)), et le lancement avec la session ;
`make bar-remove` les retire. La barre comprend des phrases simples par des règles
locales ; si l'IA est activée, elle répond aussi aux autres questions et la discussion
continue dans la barre. Aucune action ne part sans ton accord. Tes
[conversations](docs/conversations/README.md) sont gardées sur ta machine.

## Réglages et IA

« Réglages » dans le menu de la barre, ou l'engrenage de la fenêtre : adresse du service (OpenAI ou toute
API compatible), modèle, clé et prompts. L'IA est désactivée par défaut.

- La clé est gardée dans le trousseau GNOME, le reste dans `~/.config/michel/config.json`.
- L'IA reçoit seulement les éléments douteux, ceux pour lesquels tu cliques sur « Demander à
  l'IA… », et les questions posées dans la barre. Les
  secrets reconnus sont masqués, mais ce filtre peut en manquer.
- Pour un fichier, elle reçoit son nom et, si c'est un script, son début.
- Pour répondre, elle peut proposer une commande ou demander à lire un fichier : Michel te
  demande ton accord, puis lui envoie le résultat. Voir [le tutoriel](docs/questions/README.md).
- « Analyse approfondie… » lui fait mener [une enquête](docs/analyse/README.md), étape par étape.
- Elle ne peut rien exécuter elle-même, ne relève un score que de 20 points au plus (90 maximum), et son avis
  ne dispense jamais de cocher « J'ai compris le risque ».

## Langue

Français ou anglais, à choisir dans les réglages. Pour en ajouter une, il suffit d'[un
fichier à traduire](michel/locales/README.md).

## Autorisation

Aucune action ne part sans accord explicite. Un accord vaut pour une action et une
cible précises, une seule fois. Fermer la fenêtre de confirmation vaut refus. Un élément
douteux ou dangereux demande en plus de cocher « J'ai compris le risque ».
Seuls la quarantaine et le vidage du presse-papier peuvent être autorisés pour toute la
session. Une commande est toujours redemandée.

## Pas encore fait

Surveillance en arrière-plan. Les commandes
`uv run michel history|show|notify` affichent encore des exemples fictifs.

## Utilisation

La fenêtre utilise le Python et le GTK du système :
`sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-secret-1`.

```bash
make app        # ouvre la fenêtre
make shortcut   # ajoute Michel au menu des applications
make tests
```

Les commandes autorisées tournent sans terminal, depuis le dossier personnel : celles
qui demandent une saisie (dont le mot de passe `sudo`) échouent. Limite : 5 minutes.
