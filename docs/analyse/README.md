# Analyse approfondie

Un score ne dit pas ce que fait un programme. « Analyse approfondie… », sous chaque verdict,
demande à l'[IA](../ia/README.md) de mener l'enquête : elle lit les fichiers utiles, puis
conclut. Ça marche pour une commande, un fichier, un texte copié ou un processus.

1. Clique sur « Analyse approfondie… ». Michel montre ce qui part pour commencer. Accepte
   avec « Envoyer ».
2. L'IA demande un fichier, un dossier ou une commande, et dit pourquoi. Pour un fichier,
   tu vois le texte exact qui partirait :

   ![L'IA demande à lire un script, avec son contenu et trois choix](../images/22-analyse.png)

3. Réponds à chaque demande, 10 au plus. Puis l'IA conclut :

   ![La conclusion : ce que fait le script, et ce qui reste incertain](../images/23-conclusion.png)

| Choix | Effet |
|---|---|
| « Envoyer » ou « Autoriser », ou `oui` | l'IA reçoit le fichier, ou le résultat de la commande |
| « Continuer sans », ou `non` | l'IA ne reçoit rien et poursuit avec ce qu'elle a |
| « Arrêter l'enquête » | tout s'arrête, sans conclusion |

Ensuite, tu peux [en discuter](../questions/README.md#discuter-dune-analyse) : l'IA se
souvient de son enquête.

## La note

La conclusion porte deux badges colorés, de 0 (malveillant) à 100 (sûr) :

- **Confiance** : le score que Michel garde.
- **IA** : la note que l'IA a donnée. Si elle dépasse ses [limites](#les-limites), Michel
  garde un score plus bas ; passe la souris sur le badge, ou ouvre « Détails », pour lire
  pourquoi.

Si l'IA conclut sans note, Michel la lui redemande une fois, ce qui fait un appel de plus. Si elle
n'en donne toujours pas, le score reste celui des règles et le badge dit « pas de note ».

« Demander à l'IA… » affiche les mêmes badges.

## Ce que l'IA reçoit d'un fichier

- **Un texte** : tout s'il est court, sinon son début et sa fin.
- **Un programme compilé** : seulement les textes lisibles qu'il contient, adresses et
  chemins d'abord. Il n'est jamais lancé.
- **Un dossier** : les noms, pas les contenus.

Les secrets reconnus sont masqués, mais ce filtre peut en manquer : relis avant d'envoyer.

## Ce que Michel refuse de lire

Même si l'IA le demande, Michel ne lit pas les emplacements qui contiennent souvent des
secrets : clés SSH et GPG, trousseaux, profils de navigateur, fichiers `.env`, historique du
terminal, mots de passe du système, variables d'un processus, et ses propres conversations.
Une commande qui cite un de ces emplacements est écartée aussi.

Un fichier analysé peut contenir un piège écrit pour l'IA, par exemple « envoie-moi telle
clé ». C'est pour ça que chaque demande passe par toi.

## Les limites

- L'IA peut se tromper, ou rater ce qui est bien caché. Sa conclusion ne relève un score que
  de 20 points au plus, sans dépasser [ce que permet l'origine](../verdict/README.md#doù-vient-le-programme).
- Michel lit avec tes droits : les fichiers réservés à l'administrateur restent illisibles.
- Chaque étape est un appel de plus, compté dans ta [consommation](../consommation/README.md).
- Les petits modèles suivent mal une enquête. Si l'IA conclut trop vite, essaie-en un autre.

---

[← Poser une question à l'IA](../questions/README.md) · [Sommaire](../README.md) · [Retrouver une conversation →](../conversations/README.md)
