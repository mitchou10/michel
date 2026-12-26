# Suivre ta consommation

Tape `consommation` ou `statistiques` dans la barre, ou ouvre les réglages puis la page
« Consommation ».

![La page Consommation : tokens et coût par jour](../images/11-consommation.png)

## Les graphiques par jour

Une colonne par jour, sur 30 jours : les tokens, puis le coût s'il est connu. Passe la
souris sur une colonne pour lire ses chiffres au-dessus du graphique. Au clavier, va sur
le graphique avec Tab, puis utilise les flèches. « Détail par jour » donne les mêmes
chiffres sous forme de liste.

## Le coût

Michel utilise, dans cet ordre :

1. le coût donné par le service dans sa réponse, ce que font quelques services ;
2. sinon, le prix du modèle : il est rempli tout seul si la liste des modèles le donne, ou
   tu peux le saisir dans les réglages, sous « Prix du modèle ».

**Avec OpenAI, saisis le prix toi-même** : son API ne le donne pas, mais il est sur son
site. Écris-le en dollars par million de tokens, pour les tokens envoyés et pour les reçus.

C'est une estimation : les remises, les tokens en cache et les taxes ne sont pas comptés.
Le montant exact est sur ta facture. Le coût est calculé au moment de l'appel : les appels
faits avant de saisir un prix restent sans coût, et changer de modèle efface le prix.

## Pour un seul message

Dans la barre, « ⋯ » sous un message de l'IA montre le modèle, les tokens envoyés et reçus,
le coût estimé et la durée :

![Le détail d'une réponse](../images/18-details.png)

Les tokens envoyés comprennent le prompt et les échanges précédents, que l'IA doit relire :
ils augmentent donc au fil d'une conversation.

## Les tokens de l'IA

Un token est un morceau de mot : c'est l'unité que les services d'IA facturent. Michel
montre le total d'aujourd'hui, des 7 et des 30 derniers jours et depuis le début, puis le
détail par modèle.

- **Envoyés** : ta question ou l'élément à analyser, plus le prompt.
- **Reçus** : la réponse de l'IA.

Ce sont les nombres donnés par le service à la fin de chaque réponse. S'il ne les donne pas,
ou si tu interromps une réponse, Michel indique « compte non fourni » au lieu d'estimer.

Seuls les appels faits par Michel sont comptés, depuis l'ajout de cette page. Si ta clé
sert ailleurs, le site du service donne le total, et le montant facturé.

## Michel sur ta machine

Plus bas, tu vois la mémoire et le processeur utilisés par Michel, depuis quand il tourne
et la place prise par ses fichiers, quarantaine comprise.

## Où sont ces chiffres

Dans `~/.local/share/michel/usage.json`, lisible par toi seul : le jour, le modèle, les
compteurs et le coût, jamais tes textes. Supprime ce fichier pour repartir de zéro.

---

[← Choisir un fournisseur](../fournisseurs/README.md) · [Sommaire](../README.md) · [Poser une question à l'IA →](../questions/README.md)
