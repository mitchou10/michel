# Retrouver une conversation

La discussion continue dans la barre, et l'IA se souvient de ce qui a été dit dans la même
conversation. Tu peux fermer la barre et la rouvrir : tout est encore là.

Le plus récent est en haut, juste sous le champ : la réponse, puis ta question, puis les
échanges plus anciens. L'heure est sous chaque message, avec la date s'il n'est pas
d'aujourd'hui. Sous ceux de l'IA, « ⋯ » donne le
[modèle, les tokens et le coût](../consommation/README.md#pour-un-seul-message).

« Conversations » dans le menu de la barre, ou le mot `historique`, affiche tes
conversations, la plus récente en premier :

![La liste des conversations dans la barre](../images/16-conversations.png)

- **Reprendre** : clique sur une conversation, puis continue à écrire.
- **Supprimer** : clique deux fois, la seconde pour confirmer. « Tout supprimer », en bas,
  marche de la même façon. C'est définitif.
- **Recommencer** : « Nouvelle conversation », dans le même menu. Michel le fait
  aussi tout seul si la barre est restée fermée plus de 30 minutes.

Une commande proposée dans une ancienne conversation n'a plus de bouton : repose ta question
pour que l'IA la propose à nouveau.

## Ce qui est gardé

Tes questions, les réponses, les verdicts, le résultat des commandes lancées dans la barre et
les extraits de fichiers envoyés à l'IA. Les secrets reconnus sont masqués avant d'être écrits, mais ce filtre peut en manquer.

Tout est dans `~/.local/share/michel/chats`, un fichier par conversation, lisible par toi
seul. Pour ne plus rien garder, coupe « Garder les conversations » dans les réglages : les
anciennes restent jusqu'à ce que tu les supprimes.

## Ce que l'IA revoit

À chaque question, Michel lui renvoie les derniers échanges avec elle, dans la limite
d'environ 20 000 caractères. Une longue conversation coûte donc plus de tokens : pour un
nouveau sujet, commence une nouvelle conversation. Les vérifications faites par les seules
règles de Michel ne lui sont pas envoyées.

---

[← Analyser une capture d'écran](../capture/README.md) · [Sommaire](../README.md) · [Choisir la langue →](../langue/README.md)
