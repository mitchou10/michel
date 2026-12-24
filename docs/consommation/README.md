# Suivre ta consommation

Tape `consommation` ou `statistiques` dans la barre, ou ouvre les réglages puis la page
« Consommation ».

![La page Consommation : tokens par période et par modèle](../images/11-consommation.png)

## Les tokens de l'IA

Un token est un morceau de mot : c'est l'unité que les services d'IA facturent. Michel
montre le total d'aujourd'hui, des 7 et des 30 derniers jours et depuis le début, puis le
détail par modèle.

- **Envoyés** : ta question ou l'élément à analyser, plus le prompt.
- **Reçus** : la réponse de l'IA.

Ce sont les nombres donnés par le service à chaque réponse. S'il ne les donne pas, Michel
indique « compte non fourni » au lieu d'estimer.

Seuls les appels faits par Michel sont comptés, depuis l'ajout de cette page. Si ta clé
sert ailleurs, le site du service donne le total, et le montant facturé.

## Michel sur ta machine

Plus bas, tu vois la mémoire et le processeur utilisés par Michel, depuis quand il tourne
et la place prise par ses fichiers, quarantaine comprise.

## Où sont ces chiffres

Dans `~/.local/share/michel/usage.json`, lisible par toi seul : le jour, le modèle et les
compteurs, jamais tes textes. Supprime ce fichier pour repartir de zéro.

---

[← Réglages et IA](../ia/README.md) · [Sommaire](../README.md)
