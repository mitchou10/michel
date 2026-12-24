# Réglages et IA

Tape `réglages` dans la barre, ou clique sur l'engrenage de la barre ou de la fenêtre.

![Les réglages : adresse du service, modèle, clé et prompts](../images/07-reglages.png)

1. Garde l'adresse d'OpenAI, ou mets celle d'un service compatible.
2. Écris le nom du modèle et colle ta clé. Elle est gardée dans le trousseau GNOME.
3. Active « Utiliser l'IA », puis clique sur « Tester ».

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

[← Analyser les processus](../processus/README.md) · [Sommaire](../README.md)
