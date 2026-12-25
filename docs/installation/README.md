# Installer et lancer

> [!WARNING]
> **Sur Mac, Michel reste à essayer.** Le code existe, mais personne ne l'a encore lancé sur un vrai
> Mac : ne t'y fie pas. Si tu en as un, raconte ton essai dans
> [l'issue #50](https://github.com/mitchou10/michel/issues/50). Voir
> [comment obtenir l'application et l'ouvrir](../../packaging/macos/README.md).

Il faut Ubuntu avec GNOME, et ces paquets :

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-secret-1
```

Puis, dans le dossier du projet :

```bash
make bar
```

![La barre vide, qui attend une question](../images/01-barre.png)

Échap ou la croix ferme la barre ; `make bar` la rouvre. Pour l'ouvrir avec
**Super+J** et lancer Michel avec ta session : `make bar-install` (`make bar-remove`
annule).

## Ajouter Michel au menu des applications

```bash
make shortcut
```

Ou, dans les réglages : « Michel dans la liste des applications », puis « Ajouter ». Le lanceur
suit l'[icône choisie](../icone/README.md).

## Arrêter Michel

```bash
gapplication action io.github.mitchou10.Michel quit
```

---

[Sommaire](../README.md) · [La barre d'assistance →](../barre/README.md)
