# Installer et lancer

> [!WARNING]
> **Sur Mac, Michel reste à essayer.** Le code existe, mais personne ne l'a encore lancé sur un vrai
> Mac : ne t'y fie pas. Si tu en as un, raconte ton essai dans
> [l'issue #50](https://github.com/mitchou10/michel/issues/50). Voir
> [comment obtenir l'application et l'ouvrir](../../packaging/macos/README.md).
>
> **Sous Windows, c'est pareil** : raconte ton essai dans
> [l'issue #36](https://github.com/mitchou10/michel/issues/36). Voir
> [comment obtenir l'application et l'ouvrir](../../packaging/windows/README.md).

## Avec le paquet Ubuntu

Il faut Ubuntu 26.04 ou plus, avec GNOME.

1. Sur la [page des versions](https://github.com/mitchou10/michel/releases), télécharge le fichier
   `michel_…_all.deb` et sa somme de contrôle `.sha256`.
2. Dans le dossier où ils sont, vérifie le fichier, puis installe-le :

   ```bash
   sha256sum -c michel_*_all.deb.sha256
   sudo apt install ./michel_*_all.deb
   ```

Michel est alors dans la liste des applications. Dans un terminal, `michel` ouvre la fenêtre et
`michel --bar` la barre.

![La barre vide, qui attend une question](../images/01-barre.png)

Échap ou la croix ferme la barre.

L'installation ne change rien à ta session : ni raccourci, ni lancement automatique. Il n'y a pas non
plus de mise à jour automatique : pour changer de version, installe le nouveau paquet de la même
façon.

## Le raccourci et le lancement avec la session

Dans les réglages, « Lancer Michel avec la session », puis « Ajouter ». Cela ajoute aussi
**Super+J**, qui ouvre la barre, et **Super+Maj+J**, qui analyse ta dernière copie. « Retirer »
annule tout.

![Les réglages de Michel](../images/07-reglages.png)

## Retirer Michel

1. Retire d'abord le raccourci, dans les réglages, ou avec `michel --setup --remove`. Sinon Super+J
   reste réservé et n'ouvre plus rien.
2. `sudo apt remove michel`.

Tes données restent : les réglages dans `~/.config/michel`, les conversations et les **fichiers en
quarantaine** dans `~/.local/share/michel`. Restaure ceux que tu veux garder avant de supprimer ce
dossier. La clé API se supprime dans les réglages.

Si tu avais choisi une autre icône, il reste aussi un petit lanceur dans
`~/.local/share/applications`. Le bureau l'ignore une fois le paquet retiré.

## Depuis le code

Pour modifier Michel, ou l'essayer sans l'installer :

```bash
sudo apt install git make python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-secret-1
git clone https://github.com/mitchou10/michel.git
cd michel
make bar
```

`make bar-install` ajoute les raccourcis et le lancement avec la session, `make bar-remove` les
retire. `make shortcut` ajoute Michel à la liste des applications ; c'est aussi possible dans les
réglages. Garde ce dossier : ils pointent dessus. Si tu installes ensuite le paquet, clique une fois
sur « Ajouter » pour qu'ils ouvrent la version installée.

## Arrêter Michel

```bash
gapplication action io.github.mitchou10.Michel quit
```

---

[Sommaire](../README.md) · [La barre d'assistance →](../barre/README.md)
