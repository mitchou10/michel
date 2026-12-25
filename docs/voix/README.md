# Reconnaissance vocale

Tu choisis ici le service qui transformera ta voix en texte. **Pour l'instant, Michel
n'utilise pas encore le micro** : tu peux régler ce service et le tester, la dictée dans la
barre viendra ensuite.

Dans les réglages, active « Utiliser la reconnaissance vocale ». Elle est coupée au
départ, et rien n'est envoyé tant qu'elle l'est.

![Les réglages de la reconnaissance vocale](../images/30-voix.png)

1. **Adresse** : celle d'un service compatible OpenAI, en ligne ou sur ta machine. Aucun
   n'est choisi d'avance. Michel appelle `/audio/transcriptions` à cette adresse. Pour
   OpenAI, écris `https://api.openai.com/v1`.
2. **Clé** : celle de ce service. Elle est gardée dans le trousseau du système, à côté de
   celle de l'IA. Un service sur ta machine n'en demande pas en général.
3. **Modèle** : son nom, écrit à la main, par exemple `whisper-1` chez OpenAI. Le modèle qui
   répond à tes questions ne sait en général pas le faire.
4. **Langue parlée** : celle de Michel, une autre, ou « Reconnue par le service ».
5. Clique sur « Tester ».

Si ton IA et ta reconnaissance vocale sont chez le même service, active « Même adresse et
même clé que l'IA » : il ne reste que le modèle à écrire.

## Ce qui part vers le service

| Élément | Envoyé ? |
|---|---|
| le test | une seconde de son fabriqué par Michel, sans rien de privé |
| le nom du modèle et la langue parlée | à chaque appel |
| ta voix | jamais pour l'instant |

- Un son ne peut pas être masqué comme un texte. Pour que ta voix ne quitte pas ta machine,
  choisis un service qui y tourne.
- L'adresse doit commencer par `https://`, sauf sur ta machine. Si le service renvoie vers une
  autre adresse, Michel ne la suit pas.
- La clé de l'IA ne part que vers l'adresse de l'IA.
- Le texte reçu est nettoyé et limité en longueur.

Les appels apparaissent dans la page [Consommation](../consommation/README.md), avec leurs
tokens si le service les donne. Leur coût n'est pas estimé.

## Si le test échoue

| Message | À vérifier |
|---|---|
| clé API refusée | la clé |
| adresse ou modèle introuvable | l'adresse, souvent terminée par `/v1`, et le nom du modèle |
| l'adresse du service doit commencer par https:// | l'adresse : `http://` n'est accepté que pour ta machine |
| service injoignable ou incompatible | le service est-il lancé ? Sait-il transcrire un son ? |
| erreur 400 du service | le nom du modèle, souvent oublié ou mal écrit |

---

[← Changer l'icône](../icone/README.md) · [Sommaire](../README.md)
