# Mettre un fichier en quarantaine

Pour essayer, crée un faux fichier piégé, inoffensif :

```bash
printf '#!/bin/sh\necho test\n' > ~/facture.pdf.sh
```

Tape `~/facture.pdf.sh` dans la barre, puis « Mettre en quarantaine… ». Le fichier quitte
son dossier et ne peut plus être lancé. « Restaurer… » le remet à sa place, sans droit
d'exécution.

![Un fichier déguisé en facture, mis en quarantaine](../images/06-quarantaine.png)

Les fichiers isolés sont dans `~/.local/share/michel/quarantine`. Ils réapparaissent dans
la liste au prochain lancement, et peuvent donc être restaurés plus tard.

Si le fichier a changé depuis son analyse, Michel refuse de le déplacer : vérifie-le de
nouveau.

---

[← Autoriser une action](../autorisation/README.md) · [Sommaire](../README.md) · [Analyser les processus →](../processus/README.md)
