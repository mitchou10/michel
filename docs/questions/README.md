# Poser une question à l'IA

Avec une [IA réglée](../ia/README.md), pose une question dans la barre. Si elle a besoin de
regarder ta machine pour répondre, elle propose une commande et attend ta réponse :

![La barre montre la commande df et demande l'accord](../images/14-question.png)

Michel montre la commande exacte, sa note et ce qui partira vers l'IA. Clique sur
« Autoriser », ou écris `oui`. Rien n'est lancé avant. L'IA lit ensuite le résultat, répond
à ta question, et tu peux continuer :

![L'IA répond, puis la conversation continue](../images/15-conversation.png)

La réponse s'écrit au fur et à mesure que l'IA la produit. Si ton service ne sait pas le
faire, elle s'affiche d'un coup. Une commande proposée apparaît toujours entière. Tu
n'as pas envie d'attendre la fin ? Pose une autre question : Michel arrête de lire la
réponse en cours. Si une commande est en train d'être analysée, attends la fin.

Elle peut aussi demander à lire un fichier ou un dossier. Michel te montre alors le texte
exact qui partirait, et n'envoie rien avant « Envoyer ». Les emplacements qui contiennent
souvent des secrets sont [refusés d'office](../analyse/README.md#ce-que-michel-refuse-de-lire).

## Discuter d'une analyse

Après une analyse, approfondie ou non, tu peux poser tes questions dessus : « pourquoi c'est
risqué ? », « comment faire autrement ? ». Il y a deux façons :

- écris ta question juste après le verdict ;
- ou clique sur « En discuter… », dans la barre ou dans la fenêtre, puis écris-la.

L'IA ne connaît pas encore l'élément. Michel montre donc le texte exact qui partira avec ta
question :

![Michel montre l'analyse à envoyer avec la question](../images/24-discuter.png)

| Choix | Effet |
|---|---|
| « Envoyer », ou `oui` | l'IA reçoit l'analyse et ta question |
| « Ma question seule » | l'IA ne reçoit que ta question |
| « Annuler », ou `non` | rien ne part |

![L'IA répond à propos de la commande analysée](../images/25-discussion.png)

Avec « En discuter… », le texte est montré avant ta question : l'écrire et valider l'envoie.
Ensuite, la conversation continue normalement. Après une
[analyse approfondie](../analyse/README.md), l'IA sait déjà tout : rien n'est redemandé.

## Les règles

- L'IA propose, elle ne lance rien. Il lui faut une autre commande ? Michel te redemande.
- Il y a au plus 5 demandes par question, commandes et fichiers compris.
- Michel note chaque commande avec ses propres règles. Si elle est dangereuse, il l'écarte
  sans te la proposer ; si elle est douteuse, il faut cocher « J'ai compris le risque »,
  écrire `oui` ne suffit pas.
- Si tu refuses, rien n'est lancé et rien n'est envoyé.

## Ce qui part vers l'IA

Ta question, la commande et son résultat : tout s'il est court, sinon son début et sa fin.
Les secrets reconnus sont masqués, mais ce filtre peut en manquer : refuse une commande qui
affiche des données sensibles.

## Les limites

- Lis la commande : la raison donnée par l'IA peut être fausse, et les règles de Michel ne
  repèrent pas tout.
- Certains modèles ne proposent jamais de commande, ou répondent mal. Essaie-en un autre.
- Chaque étape est un appel de plus, compté dans ta [consommation](../consommation/README.md).
- L'IA ne se souvient que de la [conversation](../conversations/README.md) en cours.

---

[← Réglages et IA](../ia/README.md) · [Sommaire](../README.md) · [Analyse approfondie →](../analyse/README.md)
