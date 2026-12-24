# Michel

Assistant local pour Linux qui juge la légitimité des commandes, téléchargements et
contenus du presse-papier, avec un score de confiance.

## Ce qui marche

- Vérifier à la demande une commande, un fichier ou le presse-papier, par des règles
  locales : rien n'est envoyé sur le réseau.
- Agir : exécuter la commande, mettre un fichier en quarantaine ou le restaurer,
  vider le presse-papier.

Un score élevé veut dire « aucun signe suspect connu », pas « sûr ».

## Autorisation

Aucune action ne part sans accord explicite. Un accord vaut pour une action et une
cible précises, une seule fois. Fermer la fenêtre de confirmation vaut refus. Un élément
douteux ou dangereux demande en plus de cocher « J'ai compris le risque ».
Seuls la quarantaine et le vidage du presse-papier peuvent être autorisés pour toute la
session. Une commande est toujours redemandée.

## Pas encore fait

Surveillance en arrière-plan, avis d'un LLM, arrêt d'un processus. Les commandes
`uv run michel history|show|notify` affichent encore des exemples fictifs.

## Utilisation

La fenêtre utilise le Python et le GTK du système :
`sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1`.

```bash
make app        # ouvre la fenêtre
make shortcut   # ajoute Michel au menu des applications
make tests
```

Les commandes autorisées tournent sans terminal, depuis le dossier personnel : celles
qui demandent une saisie (dont le mot de passe `sudo`) échouent. Limite : 5 minutes.
