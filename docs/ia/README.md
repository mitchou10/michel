# Réglages et IA

Tape `réglages` dans la barre, ou clique sur l'engrenage de la barre ou de la fenêtre.

![Les réglages : adresse du service, modèle, clé et prompts](../images/07-reglages.png)

1. Garde l'adresse d'OpenAI, ou mets celle d'un service compatible.
2. Colle ta clé, puis valide avec la coche ou Entrée. Elle est gardée dans le trousseau
   GNOME. Michel te propose alors les modèles du service : clique sur celui que tu veux.
3. Active « Utiliser l'IA », puis clique sur « Tester ».

![La liste des modèles proposés, avec un filtre](../images/10-modeles.png)

Sous chaque nom, Michel affiche ce que le service indique, les plus récents d'abord :

| Information | Fournie par |
|---|---|
| date de création et propriétaire | OpenAI et la plupart des services |
| taille de contexte, c'est-à-dire la longueur de texte acceptée | certains services |
| prix et description | quelques services |

Le prix sert à [estimer ton coût](../consommation/README.md#le-coût).

L'API d'OpenAI ne donne ni prix, ni contexte, ni description : regarde son site pour les
connaître. Une information absente n'est pas affichée.

« Choisir… » rouvre cette liste. Les modèles qui ne servent pas à converser (images, voix…)
sont masqués d'après leur nom. S'il en manque un, ou si le service ne donne pas de liste,
écris son nom à la main.

Plus bas, tu peux modifier les deux prompts ; « Par défaut » rétablit l'original.

L'IA donne alors son avis sur les éléments douteux et répond à tes autres questions dans
la barre. Ces éléments et ces questions partent vers le service choisi : les secrets
reconnus sont masqués, mais évite d'y coller des données sensibles.

![Un avis de l'IA sous les raisons du score](../images/08-avis-ia.png)

## Ce qui part vers le service

| Élément | Envoyé ? |
|---|---|
| commande ou texte copié jugé douteux | oui, secrets reconnus masqués |
| script douteux | son nom et son début |
| autre fichier douteux | son nom et les indices relevés |
| question libre dans la barre | oui, secrets reconnus masqués |
| élément jugé légitime ou dangereux | non |
| processus en cours | non |

## Ce que l'IA ne peut pas faire

Elle n'exécute rien et ne relève un score que de 20 points au plus. Son avis ne dispense
jamais de cocher « J'ai compris le risque ». Changer les prompts n'y change rien.

## Si le test échoue

| Message | À vérifier |
|---|---|
| clé API refusée | la clé |
| adresse ou modèle introuvable | l'adresse et le nom du modèle |
| l'adresse doit commencer par https:// | `http://` n'est accepté que pour ta machine |
| trousseau inaccessible | le trousseau GNOME doit être déverrouillé |

---

[← Analyser les processus](../processus/README.md) · [Sommaire](../README.md) · [Suivre ta consommation →](../consommation/README.md)
