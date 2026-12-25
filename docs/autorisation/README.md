# Autoriser une action

« Exécuter… » ne lance rien : Michel montre d'abord ce qui est concerné et attend ta
réponse. Si l'élément est douteux ou dangereux, il faut en plus cocher « J'ai compris le
risque ». Fermer la demande revient à refuser.

![La demande d'accord, avec le bouton Autoriser bloqué tant que la case n'est pas cochée](../images/04-autorisation.png)

Une fois l'action autorisée, le résultat s'affiche en bas de la page :

![Le résultat de la commande echo bonjour](../images/05-resultat.png)

Une commande qui demande une saisie, comme le mot de passe de `sudo`, échoue : lance-la
toi-même dans un terminal.

Dans la barre, une commande s'autorise sur place, avec les mêmes règles. Les autres actions
ouvrent la fenêtre.

## Les règles

- Un accord vaut pour une action et une cible précises, une seule fois.
- « Ne plus demander pendant cette session » n'existe que pour la quarantaine et le
  vidage du presse-papier. Une commande est toujours redemandée.
- Une commande tourne depuis ton dossier personnel et s'arrête au bout de 5 minutes.
  Sous Windows, elle est lancée par PowerShell.

---

[← Vérifier un fichier](../fichiers/README.md) · [Sommaire](../README.md) · [Mettre un fichier en quarantaine →](../quarantaine/README.md)
