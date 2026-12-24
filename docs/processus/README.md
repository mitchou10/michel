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
| shell ou interpréteur lancé par un lecteur de documents ou de courrier | moyenne |
| ligne de commande suspecte : accès à distance, mineur, script d'internet… | selon le cas |

Il cherche aussi [d'où vient le programme](../verdict/README.md#doù-vient-le-programme). Si
c'est un interpréteur comme Python, c'est l'origine du script qui compte. Trois signes ne
comptent que si cette origine est inconnue, car ils sont banals pour un programme connu :

| Signe | Gravité |
|---|---|
| accepte des connexions venues du réseau | moyenne |
| connecté à une autre machine | faible |
| se lance tout seul (ouverture de session, tâche planifiée) | faible |

Le détail d'un processus montre toujours ces informations, même sans signe. En haut de la
liste, Michel compte les programmes d'origine inconnue : extensions d'éditeur,
conteneurs et outils installés dans ton dossier en font souvent partie.

Un signe n'est pas une preuve : un installateur légitime peut tourner depuis `/tmp`, et un
fichier « supprimé » est courant après une mise à jour. Regarde aussi le programme et
« Lancé par » avant de décider.

## Être alerté

Dans les [réglages](../ia/README.md), active « Alerter si un processus est suspect ». C'est
coupé au départ.

- Michel vérifie d'abord tout ce qui tourne déjà.
- Il regarde ensuite les nouveaux processus toutes les 5 secondes, et relit tout une fois par
  minute, car un programme peut ouvrir une connexion plus tard.
- Tu reçois une notification si un processus est douteux ou dangereux, une seule fois pour un
  même programme et les mêmes signes. « Voir » ouvre sa fiche ; s'il est déjà terminé, elle
  s'affiche sans « Arrêter ».

« Inconnu » n'alerte pas, pour ne pas te déranger sans cesse : ces programmes restent
visibles dans la liste. Michel n'arrête jamais rien tout seul.

## Arrêter un processus

« Arrêter… » demande au programme de se fermer. Il faut toujours cocher « J'ai compris le
risque », car le travail non enregistré est perdu. Michel te prévient aussi quand ta
session dépend du processus.

Si le programme ignore la demande, Michel te dit qu'il tourne encore : il ne force pas.

## Les limites

- C'est une photo à un instant donné. Même avec les alertes, un programme qui dure moins de
  5 secondes peut passer entre deux.
- Tu ne peux arrêter que tes propres processus, pas ceux du système.
- Sans droits administrateur, le chemin des programmes des autres utilisateurs est
  illisible, donc leur analyse est moins complète.
- Un programme malveillant peut choisir un nom banal et passer inaperçu.
- Seules les connexions TCP sont lues, et seulement pour tes processus.
- Pour les programmes des autres utilisateurs, l'origine vient de leur service ou de leur
  ligne de commande : le score ne dépasse pas 75.
- Cette analyse est locale. Un processus ne part vers l'IA que si tu cliques sur
  « Demander à l'IA… », puis sur « Envoyer ».

---

[← Mettre un fichier en quarantaine](../quarantaine/README.md) · [Sommaire](../README.md) · [Réglages et IA →](../ia/README.md)
