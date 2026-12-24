# Analyser les processus

Un processus est un programme en cours d'exécution. Pour voir les tiens, choisis
« Processus » dans le menu de la barre, tape `processus`, ou ouvre l'onglet « Processus » de la fenêtre.

![La liste des processus, le plus suspect en premier](../images/09-processus.png)

Les plus suspects sont en haut, puis viennent ceux qui utilisent le plus le processeur.
Le champ « Filtrer » cherche dans le nom, la commande, l'utilisateur et le PID. La liste
est lue à l'ouverture de l'onglet : clique sur la flèche pour l'actualiser.

## Ce que Michel regarde

| Signe | Gravité |
|---|---|
| programme lancé depuis un dossier temporaire | moyenne |
| programme qui tourne en mémoire, sans fichier sur le disque | haute |
| nom qui imite un processus du noyau | haute |
| fichier supprimé ou mis à jour depuis le lancement | faible |
| ligne de commande suspecte : accès à distance, mineur, script d'internet… | selon le cas |

Un signe n'est pas une preuve : un installateur légitime peut tourner depuis `/tmp`, et un
fichier « supprimé » est courant après une mise à jour. Regarde aussi le programme et
« Lancé par » avant de décider.

## Arrêter un processus

« Arrêter… » demande au programme de se fermer. Il faut toujours cocher « J'ai compris le
risque », car le travail non enregistré est perdu. Michel te prévient aussi quand ta
session dépend du processus.

Si le programme ignore la demande, Michel te dit qu'il tourne encore : il ne force pas.

## Les limites

- C'est une photo à un instant donné. Un programme très bref peut passer entre deux.
- Tu ne peux arrêter que tes propres processus, pas ceux du système.
- Sans droits administrateur, le chemin des programmes des autres utilisateurs est
  illisible, donc leur analyse est moins complète.
- Un programme malveillant peut choisir un nom banal et passer inaperçu.
- Cette analyse est entièrement locale : rien n'est envoyé à l'IA.

---

[← Mettre un fichier en quarantaine](../quarantaine/README.md) · [Sommaire](../README.md) · [Réglages et IA →](../ia/README.md)
