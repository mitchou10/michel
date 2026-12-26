# Dicter au lieu d'écrire

Tu parles, un service transforme ta voix en texte, et le texte arrive dans la barre. Tu le
relis, puis tu l'envoies toi-même. **La dictée marche sous Linux.** Elle est
écrite pour Mac et Windows, mais personne ne l'y a encore essayée avec un vrai micro.

![La barre pendant une dictée : le bouton du micro est rouge](../images/32-dictee.png)

## Choisir le service

Dans les réglages, active « Utiliser la reconnaissance vocale ». Elle est coupée au
départ, et rien n'est envoyé tant qu'elle l'est.

![Les réglages de la reconnaissance vocale](../images/30-voix.png)

1. **Fournisseur** : sur ta machine ou en ligne. Aucun n'est choisi d'avance. Seuls ceux qui
   savent reconnaître une voix sont [proposés](../fournisseurs/README.md). « Autre adresse »
   sert pour un autre service compatible OpenAI : Michel y appelle `/audio/transcriptions`.
2. **Clé** : celle de ce service. Elle est gardée dans le trousseau du système, à côté de
   celle de l'IA. Un service sur ta machine n'en demande pas en général.
3. **Modèle** : « Choisir… » montre ceux du service, reconnus à leur nom. S'il n'en annonce
   aucun, écris le nom toi-même, par exemple `whisper-1` chez OpenAI. Le modèle qui répond à
   tes questions ne sait en général pas le faire.
4. **Langue parlée** : celle de Michel, une autre, ou « Reconnue par le service ».
5. Clique sur « Tester ».

Si ton IA et ta reconnaissance vocale sont chez le même service, active « Même adresse et
même clé que l'IA » : il ne reste que le modèle à écrire.

## Parler

1. Clique sur le micro, à droite du champ. La première fois, Michel te dit où ira ta voix, et
   attend ton accord. Il le redemande si l'adresse change.

   ![L'accord demandé avant la première dictée](../images/31-accord-voix.png)

2. Parle. Tant que le micro est ouvert, le bouton est rouge et la barre compte les secondes.
   Il se coupe tout seul après une minute.
3. Clique à nouveau, ou appuie sur Entrée, pour finir. Le texte s'ajoute là où était le curseur.
4. Relis, corrige, puis appuie sur Entrée pour l'envoyer.

Sur Mac, macOS demande aussi son propre accord au premier clic. Réponds, puis clique à nouveau : le
micro ne s'ouvre jamais tout seul. La dictée n'y marche que dans l'application Michel, pas depuis le
code. macOS peut reposer la question après une mise à jour.

Sous Windows, rien n'est demandé, mais le micro peut être bloqué pour toutes les applications de
bureau : Michel te dit alors où l'autoriser. L'icône de micro de Windows, près de l'horloge, montre
aussi quand il est ouvert.

Échap annule : le micro se coupe et le son est oublié. Fermer la barre fait pareil.

## Ce qui part vers le service

| Élément | Envoyé ? |
|---|---|
| ta voix | seulement après un clic sur le micro, une fois l'adresse acceptée |
| un enregistrement vide, micro coupé | non |
| une dictée annulée pendant que tu parles | non |
| le nom du modèle et la langue parlée | à chaque appel |
| le test des réglages | une seconde de son fabriqué par Michel, sans rien de privé |

- Un son ne peut pas être masqué comme un texte : tout ce que capte le micro part, y compris
  les gens autour de toi. Pour que rien ne quitte ta machine, suis [ce guide](../voix-locale/README.md).
- Le son reste en mémoire. Michel ne l'écrit jamais sur le disque.
- L'adresse doit commencer par `https://`, sauf sur ta machine. Si le service renvoie vers une
  autre adresse, Michel ne la suit pas.
- La clé de l'IA ne part que vers l'adresse de l'IA.
- Le texte reçu est nettoyé et limité en longueur.

## Une voix ne donne jamais un accord

Quand Michel attend ta réponse, le micro se coupe et ne peut pas être rouvert. Un « oui » dicté
juste avant n'accepte rien non plus : il faut cliquer, ou l'écrire.

Les appels apparaissent dans la page [Consommation](../consommation/README.md), avec leurs
tokens si le service les donne. Leur coût n'est pas estimé.

## Si ça ne marche pas

| Message | À vérifier |
|---|---|
| Je n'ai rien entendu | le micro est-il coupé, dans les réglages de son du système ? |
| aucun micro n'est branché | le micro est-il choisi dans les réglages de son du système ? |
| micro introuvable, ou accès refusé | le son du système marche-t-il ? |
| macOS refuse l'accès au micro | sur Mac : Réglages Système, « Confidentialité et sécurité », « Micro » |
| Windows refuse l'accès au micro | Paramètres, « Confidentialité et sécurité », « Microphone » : l'accès, et celui des applications de bureau |
| il manque des paquets pour le micro | installe les paquets nommés dans le message |
| clé API refusée | la clé |
| adresse ou modèle introuvable | l'adresse, souvent terminée par `/v1`, et le nom du modèle |
| l'adresse du service doit commencer par https:// | l'adresse : `http://` n'est accepté que pour ta machine |
| service injoignable ou incompatible | le service est-il lancé ? Sait-il transcrire un son ? |
| erreur 400 du service | le nom du modèle, souvent oublié ou mal écrit |

---

[← Changer l'icône](../icone/README.md) · [Sommaire](../README.md) · [Reconnaître ta voix sur ta machine →](../voix-locale/README.md)
