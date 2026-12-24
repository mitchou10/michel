# Vérifier un fichier

Écris le chemin du fichier dans la barre, ou dépose-le dans la fenêtre. Michel le lit, sans
jamais l'ouvrir ni le lancer.

## Ce que Michel regarde

Le score part de 80, ou de 90 si le fichier vient d'un paquet vérifié. Chaque signe
[retire des points](../verdict/README.md#comment-le-score-est-calculé) :

| Type | Signe | Gravité |
|---|---|---|
| tous | nom trompeur, ou double extension comme `facture.pdf.sh` | haute |
| tous | programme déguisé en document ou en image | critique |
| script | contenu suspect, avec les mêmes règles que pour une commande | selon le cas |
| programme compilé | contenu non vérifiable, sauf s'il vient d'un paquet vérifié | moyenne |
| `.deb`, `.rpm` | s'installe avec les droits administrateur | moyenne |
| `.deb` | script d'installation dangereux | haute ou critique |
| PDF | contient du code | moyenne |
| document Office | contient des macros | moyenne |
| archive | contient un programme, ou est chiffrée | moyenne |
| archive | écrirait en dehors de son dossier | haute |
| archive | contient un script suspect | selon le cas |

[L'origine](../verdict/README.md#doù-vient-le-programme) limite ensuite le score : presque
tout ce que tu télécharges est au mieux « inconnu », même une photo.

## Dans les archives

Michel regarde dans les `.zip`, les `.tar` (aussi `.tar.gz`, `.tar.xz`, `.tar.bz2` et
`.tar.zst`) et les scripts d'installation des `.deb`. Rien n'est extrait sur ton disque.

Seul le script le plus grave compte, et la fiche donne son nom dans « Fichier en cause dans
l'archive ». Les `.7z` et `.rar` ne sont pas lus : Michel le signale.

## D'où vient le téléchargement

Certains navigateurs notent l'adresse dans le fichier. La fiche affiche alors le site dans
« Téléchargé depuis », et une adresse louche baisse le score. Firefox installé en snap,
comme sur Ubuntu, ne note rien : la ligne n'apparaît pas. Michel ne lit jamais ton historique
de navigation.

## Être alerté

Dans les [réglages](../ia/README.md), active « Alerter si un téléchargement est suspect ».
C'est coupé au départ.

- Michel lit chaque nouveau fichier du dossier Téléchargements, une fois le téléchargement
  terminé. Les fichiers déjà présents et les sous-dossiers ne sont pas vérifiés.
- Tu reçois une notification s'il est douteux ou dangereux. « Voir » ouvre sa fiche, où tu
  peux le [mettre en quarantaine](../quarantaine/README.md).
- Tout programme compilé téléchargé est au moins « douteux » : l'alerte ne veut pas dire que
  c'est un virus.

## Les limites

- Ce n'est pas un antivirus : Michel ne compare pas à une base de virus connus.
- Il lit le premier Mo d'un fichier, et s'arrête avant la fin d'une très grosse archive. Il
  l'indique alors par « archive lue en partie seulement ».
- Une archive dans une autre archive n'est pas ouverte.
- L'analyse d'un fichier de plusieurs Go peut prendre une dizaine de secondes, le temps de
  calculer son empreinte.

---

[← Comprendre le verdict](../verdict/README.md) · [Sommaire](../README.md) · [Autoriser une action →](../autorisation/README.md)
