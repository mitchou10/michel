# Changer l'icône de Michel

Ouvre les réglages : « Icône de Michel » est en haut, sous la langue.

![Les réglages, avec le choix de l'icône](../images/07-reglages.png)

| Choix | Résultat |
|---|---|
| la première, « Pastille » | l'icône par défaut |
| bouclier, robot, chat ou hibou | un dessin fourni avec Michel |
| « Choisir une image… » | ton image, en PNG, JPEG ou SVG |

L'icône change dans la barre dès que tu fermes les réglages. Un anneau autour garde la couleur
du [verdict](../barre/README.md), et toute l'icône bat pendant que Michel réfléchit :

![La barre avec le robot, entouré de vert](../images/26-icone.png)

## Ton image

- Michel en garde une petite copie carrée, prise au centre. Tu peux ensuite déplacer ou
  supprimer l'original.
- Elle reste sur ta machine, dans `~/.local/share/michel/icon.png`.
- Elle fait 5 Mo et 6000 pixels de côté au plus.
- Si la copie disparaît ou s'abîme, la pastille revient et les réglages te le disent.

## Dans le dock et la liste des applications

GNOME lit cette icône dans un lanceur, un petit fichier de ton dossier personnel. Avec le paquet
Ubuntu, Michel le crée quand tu choisis une autre icône. Depuis le code, il ne le crée que si tu le demandes : dans les réglages, « Michel dans la liste des applications », clique
sur « Ajouter ». `make shortcut` fait la même chose.

Ensuite, le lanceur suit l'icône choisie quand tu fermes les réglages. GNOME peut mettre un moment
à la rafraîchir ; sinon, ferme puis rouvre ta session. « Retirer » supprime le lanceur, et rien
d'autre.

Les notifications gardent l'icône du système.

---

[← Choisir la langue](../langue/README.md) · [Sommaire](../README.md) · [Dicter au lieu d'écrire →](../voix/README.md)
