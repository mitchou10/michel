# Réglages et IA

Tape `réglages` dans la barre, ou choisis « Réglages » dans son menu. Dans la fenêtre, c'est
l'engrenage.

Tant qu'aucun modèle n'est choisi, la barre te propose de le faire à l'ouverture :

![La barre demande l'adresse du service et la clé API](../images/13-demande-ia.png)

« Configurer l'IA » ouvre les réglages, curseur sur la clé. « Sans IA » arrête la demande :
Michel ne la refait que si tu poses une question qui a besoin d'une IA. Le bouton reste
aussi à l'accueil de la fenêtre.

![Les réglages : adresse du service, modèle, clé et prompts](../images/07-reglages.png)

1. Garde l'adresse d'OpenAI, ou mets celle d'un service compatible.
2. Colle ta clé, puis valide avec la coche ou Entrée. Elle est gardée dans le trousseau
   GNOME. Michel te propose alors les modèles du service : clique sur celui que tu veux.
3. « Utiliser l'IA » s'active tout seul au premier modèle choisi dans la liste. Clique sur
   « Tester » pour vérifier.

![La liste des modèles proposés, avec un filtre](../images/10-modeles.png)

Sous chaque nom, Michel affiche ce que le service indique, les plus récents d'abord :

| Information | Fournie par |
|---|---|
| date de création et propriétaire | OpenAI et la plupart des services |
| taille de contexte, c'est-à-dire la longueur de texte acceptée | certains services |
| prix, description et « lit les images » | quelques services |

Le prix sert à [estimer ton coût](../consommation/README.md#le-coût).

L'API d'OpenAI ne donne ni prix, ni contexte, ni description : regarde son site pour les
connaître. Une information absente n'est pas affichée.

« Modèle pour les images » sert aux [captures d'écran](../capture/README.md). Laisse-le vide si ton
modèle lit déjà les images.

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
| élément légitime, inconnu ou dangereux | seulement si tu cliques sur « Demander à l'IA… » |
| résultat d'une commande proposée par l'IA, si tu l'autorises | oui, secrets reconnus masqués |
| fichier demandé par l'IA | seulement si tu l'acceptes, après l'avoir vu |
| analyse dont tu veux discuter | seulement si tu l'acceptes, après l'avoir vue |
| capture d'écran ou image | seulement si tu l'acceptes, après l'avoir vue ; [rien n'y est masqué](../capture/README.md) |
| processus | seulement si tu le demandes : commande, origine, parent, réseau |

La [reconnaissance vocale](../voix/README.md) se règle à part, avec sa propre liste.

Ton dossier personnel est remplacé par `~`, car il contient souvent ton nom.

## Demander un avis

« Demander à l'IA… » apparaît sous chaque verdict, dans la barre et dans la fenêtre, quel
que soit le score. Michel montre d'abord exactement ce qui va partir :

![Le texte exact à envoyer, avec « Annuler » et « Envoyer »](../images/21-demander-ia.png)

Rien ne part avant « Envoyer ». Un texte qui ressemble à un mot de passe est refusé.

Pour aller plus loin, l'IA peut mener une [analyse approfondie](../analyse/README.md), en
lisant les fichiers que tu acceptes de lui montrer.

## Ce que l'IA ne peut pas faire

Elle n'exécute et ne lit rien elle-même : elle peut seulement
[demander un fichier ou une commande](../questions/README.md), que tu acceptes ou non. Elle ne relève un score que de 20 points au plus, sans dépasser 90
ni [ce que permet l'origine](../verdict/README.md#doù-vient-le-programme). Son avis ne dispense
jamais de cocher « J'ai compris le risque ». Changer les prompts n'y change rien.

## Si le test échoue

| Message | À vérifier |
|---|---|
| clé API refusée | la clé |
| adresse ou modèle introuvable | l'adresse et le nom du modèle |
| l'adresse doit commencer par https:// | `http://` n'est accepté que pour ta machine |
| trousseau inaccessible | le trousseau du système doit être déverrouillé |

---

[← Analyser les processus](../processus/README.md) · [Sommaire](../README.md) · [Suivre ta consommation →](../consommation/README.md)
