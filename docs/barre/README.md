# La barre d'assistance

| Tu tapes | Michel |
|---|---|
| une commande, ou `est-ce que ls -la est sûr ?` | l'analyse, sans la lancer |
| le chemin d'un fichier | l'analyse, sans l'ouvrir |
| `presse-papier` | analyse ce que tu [viens de copier](../presse-papier/README.md) ; ou Super+Maj+J |
| `capture` | [capture l'écran](../capture/README.md) pour l'analyser |
| `processus` | montre ce qui tourne |
| `consommation` | montre les tokens utilisés |
| `historique` | montre tes [conversations](../conversations/README.md) |
| `fenêtre` | ouvre la fenêtre |
| `réglages` ou `options` | ouvre les réglages |
| une question libre | la pose à l'[IA](../questions/README.md), qui peut te proposer une commande |
| `aide` | rappelle ce qu'il sait faire |

## Les commandes « / »

Tape `/` pour voir la liste, puis clique ou complète avec Tab :

![Les commandes de la barre](../images/19-commandes.png)

| Commande | Effet |
|---|---|
| `/usage` | tokens et coût de la conversation, du jour, du mois et en tout |
| `/modele` | montre les modèles du service : clique sur celui que tu veux |
| `/modele mini` | prend le modèle qui contient « mini », ou montre ceux qui correspondent |
| `/nouveau` | commence une nouvelle conversation |
| `/historique` | montre tes conversations |
| `/capture` | [capture l'écran](../capture/README.md) pour l'analyser |
| `/verifier`, `/processus`, `/journal`, `/reglages` | ouvrent ces pages |
| `/aide` | rappelle ce que Michel sait faire |

Un début de nom suffit, comme `/mod`, et les accents sont facultatifs. Ces commandes ne sont
ni envoyées à l'IA, ni gardées dans la conversation. Un chemin comme `/etc/hosts` reste un
fichier à vérifier. Changer de modèle garde la conversation en cours, et reprend le prix du
service s'il le donne.

## Les boutons

Sous une réponse, le haut-parleur sert à [l'écouter](../lecture/README.md), si tu as activé la lecture à
voix haute.

À droite du champ, le micro sert à [dicter](../voix/README.md), si tu as activé la reconnaissance
vocale. L'appareil photo fait une [capture](../capture/README.md), le menu mène au reste
et la croix ferme la barre :

![La barre](../images/01-barre.png)

![Le menu de la barre](../images/17-menu.png)

| Choix | Ouvre |
|---|---|
| Nouvelle conversation | une discussion vide, si une est en cours |
| Conversations | tes [conversations](../conversations/README.md) passées |
| Vérifier | tes analyses, et de quoi en lancer une |
| Processus | [ce qui tourne](../processus/README.md) |
| Consommation | [les tokens et le coût](../consommation/README.md) |
| Journal de sécurité | [ce que Michel a fait, demandé et envoyé](../journal/README.md) |
| Réglages | [l'IA](../ia/README.md), la langue et les prompts |

La version de Michel est écrite en bas du menu, et tout en bas des réglages.

La barre reste ouverte quand tu passes à une autre application. Si elle se retrouve derrière,
Super+J la ramène devant ; quand elle est déjà devant, Super+J la ferme.

Une fois la barre fermée, Michel reste en arrière-plan ; pour l'arrêter complètement, voir
[Installer et lancer](../installation/README.md#arrêter-michel).

Dans la fenêtre, la flèche en haut à gauche ramène à la barre, avec la conversation en cours. Les
réglages ouverts depuis la barre y ramènent aussi quand tu les fermes.

Voici sa réponse à une commande piégée classique :

![La barre déconseille une commande qui lance un script venu d'internet](../images/02-barre-danger.png)

La pastille donne le verdict :

| Couleur | Score | Sens |
|---|---|---|
| verte | 70 à 100 | aucun signe suspect connu, ce qui ne garantit rien |
| jaune | 35 à 69 | douteux, à vérifier |
| rouge | 0 à 34 | dangereux, à éviter |

Si Michel n'a reconnu ni commande ni fichier, il lui faut une [IA](../ia/README.md) pour
répondre : il te propose de la configurer, ou répond « Je n'ai pas compris » si tu l'as
coupée.

---

[← Installer et lancer](../installation/README.md) · [Sommaire](../README.md) · [Vérifier ce que tu copies →](../presse-papier/README.md)
