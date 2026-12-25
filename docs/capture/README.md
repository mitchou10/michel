# Analyser une capture d'écran

Une fausse mise à jour, un faux CAPTCHA ou une page qui demande de payer ne sont ni un
fichier, ni une commande. Montre-les à Michel avec une image.

## Prendre la capture

Clique sur l'appareil photo, dans la barre ou dans la fenêtre, ou tape `/capture`. Michel se
cache, puis l'outil de capture de ton système s'ouvre : choisis une zone, une fenêtre ou tout
l'écran. Michel ne capture jamais rien tout seul, et l'IA ne peut pas le lui demander.

Tu as déjà l'image ?

| Tu as | Fais |
|---|---|
| une image copiée | colle-la dans la barre, ou écris `presse-papier` |
| un fichier PNG, JPEG ou WebP | vérifie-le, puis « Montrer l'image à l'IA… » |

## Choisir ce que l'IA verra

![L'aperçu de la capture, avec une adresse cachée](../images/27-capture.png)

> [!IMPORTANT]
> Michel sait masquer un mot de passe dans un texte, mais pas dans une image. Regarde bien
> l'aperçu : il part tel quel.

Trace un rectangle sur l'image, puis choisis :

| Bouton | Effet |
|---|---|
| Recadrer | ne garde que ce rectangle |
| Cacher | le remplace par du noir, pour de bon |
| Tout remettre | revient à l'image de départ |

Rien ne part avant « Envoyer », ou `oui`.

## Lire le résultat

![L'IA reconnaît une fausse alerte](../images/28-capture-avis.png)

L'IA peut baisser le score, mais jamais le relever : une image seule ne prouve rien. Même avec
une très bonne note de l'IA, elle reste « inconnue », à 60 au plus.

« En discuter… » permet de poser des questions. L'image repart alors avec ta question, après un
nouvel accord, puis reste dans la conversation jusqu'à ce que tu en commences une autre. Tant
qu'elle y est, l'IA ne peut proposer ni commande, ni lecture de fichier : un texte piégé dans
l'image ne peut donc rien déclencher.

## Quel modèle ?

Tous ne savent pas lire une image. Dans les [réglages](../ia/README.md), « Modèle pour les
images » permet d'en choisir un autre que pour le texte.

| Ce que dit le service | Michel |
|---|---|
| le modèle lit les images | propose l'envoi |
| il ne les lit pas | l'explique, et n'envoie rien |
| rien, comme OpenAI | te prévient, et propose de tester le modèle |

Le test envoie une image fabriquée, avec des bandes de couleur dans un ordre tiré au sort : un
modèle qui ne la voit pas ne peut pas deviner. Ta capture ne part pas. Un test réussi est retenu.

## Ce qui est gardé

- Michel n'écrit jamais l'image sur le disque, même dans tes
  [conversations](../conversations/README.md). Il efface aussi le fichier temporaire du système.
- Ton système peut garder sa propre copie, souvent dans le dossier Images. Michel te dit où, et ne
  l'efface pas.
- L'image est réduite si elle est très grande. Les informations cachées du fichier, comme l'auteur
  ou le lieu, sont retirées avant l'envoi.
- Ce que le service fait de l'image dépend de lui.

## Les limites

- Un modèle peut se tromper, ou ne pas voir un petit texte. Recadre sur l'essentiel.
- Le prix d'une image varie selon le service. Avec un modèle à part, le coût n'est estimé que si le
  service le donne.
- Sur Mac, macOS demande d'abord ton accord : Réglages Système, « Confidentialité et sécurité »,
  « Enregistrement de l'écran ». Relance ensuite Michel. Sans cet accord, il ne capture rien.
- Sous Windows, l'outil met l'image dans le presse-papier : elle remplace ce que tu avais copié.
  Il peut aussi en garder une copie dans Images, dossier « Captures d'écran ».

---

[← Analyse approfondie](../analyse/README.md) · [Sommaire](../README.md) · [Retrouver une conversation →](../conversations/README.md)
