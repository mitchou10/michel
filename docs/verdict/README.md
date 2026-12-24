# Comprendre le verdict

« Détails » ouvre la fenêtre, avec toutes les raisons du score. Tu peux aussi l'ouvrir
avec `make app`, puis taper une commande, choisir un fichier ou en déposer un.

![La fenêtre montre le score, le contenu analysé et les raisons](../images/03-detail.png)

## Comment le score est calculé

Une commande ou un texte copié part de 90, un fichier de 80. Chaque indice retire des
points, une seule fois :

| Gravité | Points | Exemple |
|---|---|---|
| faible | 10 | `sudo`, connexion non chiffrée |
| moyenne | 35 | adresse IP brute, `chmod 777` |
| haute | 65 | script d'internet lancé directement |
| critique | 90 | effacement du dossier personnel, clés envoyées ailleurs |

## Ce que Michel ne voit pas

Il cherche des signes connus. Une attaque nouvelle ou bien cachée peut obtenir un bon
score, et il n'examine pas l'intérieur d'un programme compilé. Ce n'est pas un antivirus.

---

[← La barre d'assistance](../barre/README.md) · [Sommaire](../README.md) · [Autoriser une action →](../autorisation/README.md)
