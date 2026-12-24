# Poser une question à l'IA

Avec une [IA réglée](../ia/README.md), pose une question dans la barre. Si elle a besoin de
regarder ta machine pour répondre, elle propose une commande et attend ta réponse :

![La barre propose la commande df pour connaître la place libre](../images/14-question.png)

« Non » arrête là. « Voir et décider… » ouvre la fenêtre, qui montre la commande exacte, à
quoi elle sert et ce qui partira vers l'IA. Rien n'est lancé avant « Autoriser » :

![La demande d'accord prévient que le résultat sera envoyé à l'IA](../images/15-accord-commande.png)

Une fois la commande terminée, l'IA lit son résultat et répond à ta question :

![La question, le résultat de la commande et la réponse de l'IA](../images/16-reponse.png)

## Les règles

- L'IA propose, elle ne lance rien. Il lui faut une autre commande ? Michel te redemande.
- Il y a au plus 5 commandes par question.
- Michel note chaque commande avec ses propres règles. Si elle est dangereuse, il l'écarte
  sans te la proposer ; si elle est douteuse, il faut cocher « J'ai compris le risque ».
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
- Une nouvelle question repart de zéro : l'IA ne se souvient pas de la précédente.

---

[← Réglages et IA](../ia/README.md) · [Sommaire](../README.md) · [Autoriser une action](../autorisation/README.md)
