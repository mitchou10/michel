# Comprendre le verdict

« Détails » ouvre la fenêtre, avec toutes les raisons du score. Tu peux aussi l'ouvrir
avec `make app`, puis taper une commande, choisir un fichier ou en déposer un.

![La fenêtre montre le score, le contenu analysé et les raisons](../images/03-detail.png)

## Comment le score est calculé

Une commande ou un texte copié part de 90, un [fichier](../fichiers/README.md) de 80. Chaque indice retire des
points, une seule fois :

| Gravité | Points | Exemple |
|---|---|---|
| faible | 10 | `sudo`, connexion non chiffrée |
| moyenne | 35 | adresse IP brute, `chmod 777` |
| haute | 65 | script d'internet lancé directement |
| critique | 90 | effacement du dossier personnel, clés envoyées ailleurs |

Michel reconnaît aussi les commandes PowerShell et `cmd` suspectes, même sous Linux : un script
Windows peut arriver dans un téléchargement ou une copie. Il lit celles qui sont cachées en
base64 ou coupées en morceaux.

## D'où vient le programme

Ne rien trouver de suspect ne suffit pas pour un bon score. Michel cherche aussi une preuve
de l'origine de chaque programme, et cette origine fixe le score maximal :

| Origine | Score maximal |
|---|---|
| paquet Ubuntu, fichier identique à celui du paquet ; snap ; commande intégrée au terminal | 90 |
| service du système, flatpak, programme installé par un administrateur hors paquet, code donné dans la commande | 75 |
| inconnue : script personnel, programme de ton dossier, de `/tmp` ou d'un conteneur | 60 |
| paquet Ubuntu, mais fichier modifié depuis | verdict « dangereux » |

Si une commande lance plusieurs programmes, le moins sûr décide. Un fichier que toi, ou un
programme lancé par toi, pouvez modifier n'est jamais une preuve : son origine est inconnue.

## Les quatre verdicts

| Verdict | Quand |
|---|---|
| probablement légitime | score de 70 ou plus |
| inconnu | pas de signe grave, mais aucune preuve d'origine |
| douteux | des signes suspects, score de 35 à 69 |
| dangereux | score sous 35 |

![Un script dont Michel ne connaît pas l'origine](../images/20-inconnu.png)

« Inconnu » n'est pas une accusation : tes propres scripts le sont. Vérifie simplement d'où
vient le programme avant de t'y fier. Pour l'exécuter, il faut cocher « J'ai compris le
risque ».

Pour un deuxième avis, même à 90, clique sur
[« Demander à l'IA… »](../ia/README.md#demander-un-avis).

## Ce que Michel ne voit pas

Il cherche des signes connus. Une attaque nouvelle ou bien cachée peut obtenir un bon
score, et il n'examine pas l'intérieur d'un programme compilé. Un paquet installé depuis
un dépôt ajouté à la main compte comme un paquet Ubuntu, et un attaquant devenu
administrateur peut fausser la vérification. Ce n'est pas un antivirus.

---

[← Vérifier ce que tu copies](../presse-papier/README.md) · [Sommaire](../README.md) · [Vérifier un fichier →](../fichiers/README.md)
