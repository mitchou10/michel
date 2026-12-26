# Garder un journal de sécurité

Michel note ce qu'il analyse, ce que tu acceptes ou refuses, ce qu'il fait et ce qu'il envoie. Après
un problème, tu peux ainsi revoir ce qui s'est passé. Le journal est activé au départ, car un audit a
besoin de ce qui vient **avant** le problème.

![Les réglages du journal](../images/36-journal.png)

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

Ce qui mérite un regard porte `"security": true` : une action bloquée faute d'accord, un élément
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

Chaque ligne est un objet JSON. Pour voir ce qui mérite un regard, sous Linux :

```bash
grep -h '"security":true' ~/.local/share/michel/journal/*.jsonl
```

## Vérifier qu'il n'a pas été modifié

Chaque entrée contient l'empreinte de la précédente. « Vérifier » dit si une ligne a été changée,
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
