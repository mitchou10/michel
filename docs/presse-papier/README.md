# Vérifier ce que tu copies

Copier une commande trouvée sur internet, puis la coller dans un terminal, est un piège
classique. Michel peut la vérifier avant que tu la colles, de deux façons.

## Avec le raccourci

Copie, puis appuie sur **Super+Maj+J** : la barre s'ouvre avec le verdict. Sous Windows et sur Mac,
c'est [un autre raccourci](../installation/README.md).

Il s'[ajoute dans les réglages](../installation/README.md). Si tu avais ajouté Super+J avant l'arrivée de ce
raccourci, clique une fois sur « Retirer », puis « Ajouter ». Sans raccourci, écris `presse-papier` dans la barre.

## Avec une notification

Dans les [réglages](../ia/README.md), « Quand je copie une commande ou un lien » propose :

![Les réglages, avec le choix pour les copies](../images/07-reglages.png)

| Choix | Effet |
|---|---|
| Ne rien faire | aucune surveillance ; c'est le choix de départ |
| Alerter si c'est suspect | une notification si la copie est douteuse ou dangereuse |
| Toujours proposer de l'analyser | aussi « Analyser avec Michel ? » pour toute commande ou tout lien |

Clique sur « Analyser » pour ouvrir la barre avec le verdict. Un texte ordinaire ne
déclenche rien.

## Tes données

- Pour surveiller, Michel lit chaque texte que tu copies, mots de passe compris. C'est pour
  ça que la surveillance est coupée au départ.
- L'analyse se fait sur ta machine. Rien ne part vers l'IA, sauf si tu cliques sur
  « Demander à l'IA… » ou « Analyse approfondie… » et que tu acceptes.
- Les copies ne sont pas écrites sur le disque. En mémoire, Michel n'en garde qu'une
  empreinte, et le texte de la dernière alerte.
- Sur Mac, Michel ignore ce qu'un gestionnaire de mots de passe a marqué comme secret.
- La notification dit pourquoi c'est suspect, sans montrer le texte copié.

## Les limites

- La surveillance ne marche que si Michel tourne en arrière-plan.
- L'alerte arrive juste après la copie, mais elle n'empêche pas de coller.
- GNOME ne permet pas d'ajouter « Analyser avec Michel » au clic droit des autres
  applications.
- Si « Clique sur la barre » s'affiche, GNOME n'a pas mis la barre devant : un clic suffit.

---

[← La barre d'assistance](../barre/README.md) · [Sommaire](../README.md) · [Comprendre le verdict →](../verdict/README.md)
