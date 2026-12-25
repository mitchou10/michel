# Installer et lancer

| Ton système | Il faut | Fichier | État |
|---|---|---|---|
| [Ubuntu](#avec-le-paquet-ubuntu) | 26.04 ou plus, avec GNOME | `.deb` | prêt |
| [Mac](#sur-mac) | macOS 15 ou plus, Apple Silicon | `.dmg` | à essayer |
| [Windows](#sous-windows) | Windows 10 ou 11, 64 bits | `.zip` | à essayer |

Tous sont sur la [page des versions](https://github.com/mitchou10/michel/releases), avec leur somme de
contrôle `.sha256`. Il n'y a pas de mise à jour automatique.

> [!WARNING]
> **« À essayer »** : les tests automatiques passent, mais personne n'a encore utilisé Michel sur un
> vrai Mac ou un vrai PC Windows. Ne t'y fie pas. Si tu l'essaies, raconte-le dans
> [l'issue #50](https://github.com/mitchou10/michel/issues/50) pour Mac, ou
> [l'issue #68](https://github.com/mitchou10/michel/issues/68) pour Windows.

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

L'installation ne change rien à ta session : ni raccourci, ni lancement automatique. Pour changer de
version, installe le nouveau paquet de la même façon.

## Sur Mac

1. Vérifie le fichier : `shasum -a 256 -c Michel-*-arm64.dmg.sha256`.
2. Ouvre le `.dmg` et glisse Michel dans Applications.
3. Ouvre Michel. macOS le bloque, car il n'est pas signé avec un compte développeur Apple.
   [Comment l'autoriser, lui seul](../../packaging/macos/README.md#louvrir).

La première alerte et la première capture demandent chacune ton accord dans macOS. Il peut le
redemander après une mise à jour.

## Sous Windows

1. Vérifie le fichier : [comment faire](../../packaging/windows/README.md#louvrir).
2. Extrais tout le dossier là où il restera, puis ouvre `Michel.exe`. Windows prévient que l'éditeur
   est inconnu, car l'application n'est pas signée.

![La barre sous Windows, qui rappelle que Michel reste à essayer](../images/29-windows.png)

Rien à installer, et pas besoin des droits administrateur. Ne désactive jamais Microsoft Defender.

## Le raccourci et le lancement avec la session

| | Linux | Mac | Windows |
|---|---|---|---|
| Ouvrir la barre | Super+J | Ctrl+Option+J | Ctrl+Alt+J |
| Analyser ta dernière copie | Super+Maj+J | Ctrl+Option+Maj+J | Ctrl+Alt+Maj+J |

Dans les réglages, « Lancer Michel avec la session », puis « Ajouter ». Sous Linux, cela ajoute aussi
les deux raccourcis. Sur Mac et sous Windows, ils marchent tout seuls tant que Michel tourne.
« Retirer » annule tout.

![Les réglages de Michel](../images/07-reglages.png)

## Retirer Michel

Sous Windows, suis [cette liste](../../packaging/windows/README.md#le-retirer). Sur Mac, retire le
lancement avec la session et la clé API dans les réglages, restaure les fichiers en quarantaine que
tu veux garder, puis supprime l'application et `~/Library/Application Support/michel`.

Sous Ubuntu :

1. Retire d'abord le raccourci, dans les réglages, ou avec `michel --setup --remove`. Sinon Super+J
   reste réservé et n'ouvre plus rien.
2. `sudo apt remove michel`.

Tes données restent : les réglages dans `~/.config/michel`, les conversations et les **fichiers en
quarantaine** dans `~/.local/share/michel`. Restaure ceux que tu veux garder avant de supprimer ce
dossier. Les clés API se suppriment dans les réglages.

Si tu avais choisi une autre icône, il reste aussi un petit lanceur dans
`~/.local/share/applications`. Le bureau l'ignore une fois le paquet retiré.

## Depuis le code

Sous Ubuntu, pour modifier Michel ou l'essayer sans l'installer :

```bash
sudo apt install git make python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-secret-1 \
  gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good
git clone https://github.com/mitchou10/michel.git
cd michel
make bar
```

`make bar-install` ajoute les raccourcis et le lancement avec la session, `make bar-remove` les
retire. `make shortcut` ajoute Michel à la liste des applications ; c'est aussi possible dans les
réglages. Garde ce dossier : ils pointent dessus. Si tu installes ensuite le paquet, clique une fois
sur « Ajouter » pour qu'ils ouvrent la version installée.

## Arrêter Michel

Sous Linux :

```bash
gapplication action io.github.mitchou10.Michel quit
```

---

[Sommaire](../README.md) · [La barre d'assistance →](../barre/README.md)
