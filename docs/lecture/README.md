# Écouter les réponses

Michel peut lire ses réponses à voix haute, avec la voix de ta machine ou celle d'un service.
C'est coupé au départ. **Ça marche sous Linux.** C'est écrit pour Mac et Windows, mais personne ne l'y
a encore essayé.

![Une réponse en cours de lecture : le bouton sert à l'arrêter](../images/35-ecouter.png)

## Activer la lecture

Dans les réglages, active « Lire les réponses à voix haute », puis clique sur « Tester ».

![Les réglages de la lecture à voix haute](../images/34-lecture.png)

- **Lire chaque réponse sans attendre un clic** : coupé au départ. Michel lit alors les verdicts et
  les réponses de l'IA quand elles arrivent dans la barre ouverte, mais pas les alertes.
- **Langue lue** : celle de Michel, ou une autre.
- **Vitesse** : de lente à très rapide.
- **Voix** : celles de ta machine pour cette langue.

Avec une voix de ta machine, le texte n'en sort pas. Les voix viennent du système :

| Système | D'où viennent les voix | S'il en manque une |
|---|---|---|
| Linux | Speech Dispatcher, déjà présent sur Ubuntu | `sudo apt install speech-dispatcher speech-dispatcher-espeak-ng` |
| macOS | les voix de macOS, sauf celles de Siri | Réglages Système, « Accessibilité », puis la voix du système |
| Windows | les voix de Windows, sauf celles du Narrateur dites « naturelles » | Paramètres, « Heure et langue », puis « Voix » |

## Écouter et arrêter

Clique sur le haut-parleur, sous la réponse. Pour faire taire Michel :

- clique à nouveau sur le bouton ;
- appuie sur Échap, la barre reste ouverte ;
- pose une autre question, ou ferme la barre ;
- ouvre le micro : Michel ne parle jamais pendant une [dictée](../voix/README.md).

Le code et les longues commandes ne sont pas épelés : Michel dit qu'ils sont à l'écran. Un texte très
long est coupé après environ quatre minutes.

## Utiliser un service

Les voix en ligne sont souvent plus naturelles, mais elles reçoivent le texte. Active « Utiliser un
service au lieu de la voix de ta machine », puis choisis :

1. **Fournisseur** : sur ta machine ou en ligne. Seuls ceux qui savent parler sont
   [proposés](../fournisseurs/README.md). « Autre adresse » sert pour un autre service compatible
   OpenAI : Michel y appelle `/audio/speech` et demande un son WAV.
2. **Clé** : celle de ce service, gardée dans le trousseau. Elle n'est partagée ni avec l'IA, ni avec
   la dictée.
3. **Modèle** et **voix** : « Choisir… » montre ceux du service. S'il n'en annonce aucun, écris leur
   nom.

Au premier clic sur le haut-parleur, Michel te dit où ira le texte et attend ton accord. Il le
redemande si l'adresse change.

| Élément | Envoyé au service ? |
|---|---|
| la réponse que tu écoutes | oui, une fois l'adresse acceptée |
| chaque réponse et chaque verdict | seulement si tu as activé la lecture sans clic |
| les secrets reconnus | non, ils sont masqués, mais ce filtre peut en manquer |
| le code et les longues commandes | non |
| le test des réglages | une phrase de Michel, sans rien de privé |

Le son reçu reste en mémoire, jamais sur le disque. Si la voix de ta machine ou le service échoue,
Michel le dit, et n'essaie pas l'autre à ta place.

Les appels apparaissent dans la page [Consommation](../consommation/README.md). Leur coût n'est pas
estimé : ces services facturent souvent au nombre de caractères.

## Une demande d'accord ne s'écoute pas

Elle n'a pas de haut-parleur : la commande exacte se lit à l'écran, puis tu cliques ou tu écris
« oui ». Écouter une réponse n'autorise jamais rien.

## Si ça ne marche pas

| Message | À vérifier |
|---|---|
| aucune voix n'est installée | installe les paquets nommés dans le message |
| aucune voix pour cette langue | choisis une autre langue, ou ajoute une voix au système |
| le programme de voix s'est arrêté | le son du système marche-t-il ? |
| il manque des paquets pour le son | installe les paquets nommés dans le message |
| je n'arrive pas à jouer ce son | le son du système marche-t-il ? |
| clé API refusée | la clé |
| adresse ou modèle introuvable | l'adresse, souvent terminée par `/v1`, et le nom du modèle |
| service incompatible | le service sait-il renvoyer un son WAV ? |
| erreur 400 du service | le nom du modèle ou de la voix |

---

[← Reconnaître ta voix sur ta machine](../voix-locale/README.md) · [Sommaire](../README.md) · [Garder un journal de sécurité →](../journal/README.md)
