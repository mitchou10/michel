# Garder un journal de sécurité

Michel note ce qu'il analyse, ce que tu acceptes ou refuses, ce qu'il fait et ce qu'il envoie. Après
un problème, tu peux ainsi revoir ce qui s'est passé. Le journal est activé au départ, car un audit a
besoin de ce qui vient **avant** le problème.

## Lire le journal

Écris `/journal` dans la barre, ou choisis « Journal de sécurité » dans son menu. Dans les réglages, c'est
aussi l'onglet « Journal ».

![La page du journal](../images/37-journal-page.png)

La page montre d'abord ce qui mérite un regard : une action bloquée, un élément dangereux autorisé
quand même, une protection coupée. Pour voir le reste, change « Montrer ». Tu peux aussi choisir une
période, ou chercher un mot, un fichier, une adresse.

## Suivre une histoire

Clique sur une entrée pour voir tout ce qu'elle contient. En haut, « Toute l'histoire » montre dans
l'ordre ce qui concerne le même élément : l'analyse, ta réponse, l'action et son résultat.

![Le détail d'une entrée](../images/38-journal-detail.png)

## Répondre aux questions d'un audit

| Question | Où regarder |
|---|---|
| Une action a-t-elle tourné sans accord ? | À regarder d'abord : « Action bloquée » ; Actions : la ligne « Accord valable » |
| Qu'est-ce qui était dangereux et a été autorisé ? | À regarder d'abord : « Accord donné », puis son histoire |
| Qu'est-ce qui est parti, et où ? | Envois et réponses |
| L'IA a-t-elle demandé un fichier sensible ? | Fichiers demandés par l'IA |
| L'IA a-t-elle trop monté un score ? | Analyses : « Avis de l'IA », avec les trois scores |
| Une protection a-t-elle été coupée ? | Réglages |
| Que s'est-il passé avant un incident ? | Tout, avec la période |
| Le journal a-t-il été modifié ? | la première ligne de la page |

## Ce qui est noté

| Type | Exemples |
|---|---|
| `analysis` | un élément vérifié, son score, ses raisons ; la note de l'IA et si Michel l'a limitée |
| `consent` | la question, la cible, ta réponse, cliquée ou écrite ; une demande fermée sans réponse |
| `action` | commande, quarantaine, restauration, arrêt d'un processus : début, fin, erreur |
| `network` | chaque appel à un service : adresse, modèle, sorte de contenu, taille, résultat |
| `file` | un fichier demandé par l'IA, lu ou refusé |
| `alert` | une alerte montrée, puis ouverte |
| `settings` | un réglage changé ; une clé ajoutée ou supprimée, jamais sa valeur |
| `app` | démarrage, arrêt, mise à jour, erreur imprévue |

Ce qui mérite un regard est marqué d'un triangle, et porte `"security": true` dans le fichier : une action bloquée faute d'accord, un élément
dangereux autorisé quand même, un fichier sensible refusé à l'IA, une nouvelle adresse, une
surveillance coupée, une clé refusée.

Les entrées d'un même élément ont le même numéro `item` pendant une session : l'analyse, l'accord,
l'action et son résultat se suivent.

## Ce qui n'est pas noté

- Aucune clé.
- Les secrets reconnus sont masqués, mais ce filtre peut en manquer. Une commande est gardée en
  entier : évite d'y écrire un mot de passe.
- Un texte copié, une question, un fichier lu par l'IA, le résultat d'une commande : seule leur taille
  est gardée. Une image ou un son : la taille aussi.

« Garder aussi le contenu pendant 24 heures » ajoute les textes copiés, les fichiers lus par l'IA et les
résultats des commandes, secrets reconnus masqués. Cette option se coupe toute seule.

## Où il est, et combien de temps

Le dossier est écrit sous « Garder un journal ». Il ne quitte pas ta machine : Michel ne l'envoie à
personne, et refuse de le montrer à l'IA. Sous Linux et macOS, seul ton compte peut le lire. Sous
Windows, il est dans ton dossier personnel.

Michel le garde 90 jours et 50 Mo au plus, à changer dans les réglages. Les plus anciennes entrées
partent d'abord, et le journal le note.

![Les réglages du journal](../images/36-journal.png)

## L'exporter

« Exporter… » copie la période choisie dans un fichier, quel que soit le filtre. Michel dit d'abord ce
que ce fichier contiendra. Relis-le avant de le partager : on y voit tes commandes, des noms de fichiers
et des adresses. L'export est noté dans le journal.

Chaque ligne du fichier est un objet JSON, copié tel quel : ses empreintes restent vérifiables.

## Vérifier qu'il n'a pas été modifié

Chaque entrée contient l'empreinte de la précédente. Michel vérifie le journal quand tu ouvres la page,
et « Vérifier » recommence. Il dit si une ligne a été changée,
retirée ou abîmée. Une ligne coupée par un arrêt brutal de la machine est signalée aussi.

Cette vérification a une limite : un programme qui a tes droits peut réécrire tout le journal, ou en
couper la fin, sans que Michel le voie. Elle aide à remarquer un changement, elle ne prouve pas qu'il
n'y en a eu aucun.

## Si le journal ne peut pas s'écrire

Si le disque est plein, par exemple, Michel le dit. Avant une action, il te prévient qu'elle ne laissera
pas de trace, et attend ton accord. Un accord donné pour toute la session ne suffit plus.

## Le couper ou le supprimer

Coupe « Garder un journal » : c'est la dernière chose notée. « Supprimer… » efface tout, après une
confirmation, et le nouveau journal commence par le dire.

---

[← Écouter les réponses](../lecture/README.md) · [Sommaire](../README.md)
