# Le code de Michel

| Fichier | Rôle |
|---|---|
| [app.py](app.py) | fenêtre principale, demande d'accord, processus en arrière-plan |
| [bar.py](bar.py) | barre d'assistance |
| [icon.py](icon.py), [icons](icons) | icône de Michel : pastille, dessins fournis ou image choisie |
| [watch.py](watch.py) | surveille le presse-papier, les processus et les téléchargements, et envoie les notifications |
| [preferences.py](preferences.py) | fenêtre des réglages |
| [process_view.py](process_view.py) | onglet des processus |
| [intent.py](intent.py) | comprend ce qui est tapé dans la barre |
| [slash.py](slash.py) | commandes « / » de la barre |
| [rules.py](rules.py) | règles qui repèrent les signes suspects |
| [patterns.py](patterns.py) | cherche les morceaux d'une règle dans l'ordre, sans relire le texte |
| [windows_rules.py](windows_rules.py) | règles pour les commandes PowerShell et `cmd` |
| [origin.py](origin.py) | d'où vient un programme : paquet, snap, inconnu… |
| [archives.py](archives.py) | regarde dans les archives et les paquets, sans rien extraire |
| [provenance.py](provenance.py) | site d'où un fichier a été téléchargé |
| [activity.py](activity.py) | réseau, démarrage automatique et parent d'un processus |
| [processes.py](processes.py) | note les processus en cours |
| [analysis.py](analysis.py) | transforme ces signes en score |
| [llm.py](llm.py) | avis de l'IA et ses garde-fous |
| [service.py](service.py) | appels au service : adresse vérifiée, redirections refusées, erreurs lisibles |
| [anthropic.py](anthropic.py) | traduit vers le format d'Anthropic, et retour |
| [providers.py](providers.py) | fournisseurs connus : adresse, prix, ce qu'ils savent faire |
| [keys.py](keys.py) | clé de chaque service, qui ne part que vers son serveur |
| [voice.py](voice.py) | transforme un son en texte, par un service choisi à part |
| [dictation.py](dictation.py) | micro de la barre : écoute, puis texte à relire |
| [speech.py](speech.py) | lit un texte à voix haute, par la machine ou un service choisi à part |
| [elevenlabs.py](elevenlabs.py) | le format d'ElevenLabs, pour parler et pour écouter |
| [aloud.py](aloud.py) | haut-parleur sous chaque réponse : écouter, puis faire taire |
| [reading.py](reading.py) | lit un fichier demandé par l'IA, et refuse les emplacements sensibles |
| [catalog.py](catalog.py) | lit la liste des modèles du service |
| [usage.py](usage.py), [usage_page.py](usage_page.py) | tokens utilisés, ressources de Michel, et leur page |
| [chart.py](chart.py) | graphique en colonnes, une par jour |
| [chats.py](chats.py) | conversations gardées sur le disque |
| [vision.py](vision.py), [picture.py](picture.py) | images montrées à l'IA : essai du modèle, recadrage, zones cachées |
| [redact.py](redact.py) | masque les secrets avant un envoi |
| [journal.py](journal.py) | journal de sécurité : écrire, limiter, vérifier, chercher, exporter |
| [journal_view.py](journal_view.py), [journal_page.py](journal_page.py) | ses entrées en mots simples, et leur page |
| [actions.py](actions.py) | actions, et l'autorisation qui les protège |
| [settings.py](settings.py) | réglages |
| [i18n.py](i18n.py), [locales](locales/README.md) | choix de la langue, et une traduction par fichier |
| [platforms](platforms/README.md) | tout ce qui dépend du système : processus, paquets, trousseau, raccourcis, lanceur |
| [setup.py](setup.py) | ajoute ou retire Michel de la session (commandes `make`) |
| [models.py](models.py) | l'événement analysé |
| [render.py](render.py), [notify.py](notify.py), [cli.py](cli.py), [demo.py](demo.py) | rendu terminal et notifications, encore sur des exemples fictifs |

## Le trajet d'une demande

1. `intent.py` reconnaît une commande, un fichier ou le presse-papier.
2. `rules.py` relève les signes suspects, `origin.py` cherche d'où vient le programme, et
   `analysis.py` calcule le score.
3. Si c'est douteux et que l'IA est activée, `llm.py` demande son avis. Sinon,
   l'utilisateur peut le demander lui-même, après avoir vu ce qui part.
4. La barre ou la fenêtre affiche le verdict.
5. Pour agir, la fenêtre demande l'accord, puis `Gate.execute` lance l'action. Pour une
   commande, la barre peut aussi le demander, par `Michel.grant`.

## À respecter

- Toute action passe par `Gate.execute`, et `Gate.grant` ne suit qu'un accord explicite.
- Un texte analysé passe par `clean` avant d'être affiché, jamais comme du balisage.
- Aucun texte ne part sur le réseau sans passer par `redact`. Une image ou un son ne peut pas
  l'être.
- Une voix ne donne jamais un accord : toute demande d'accord coupe d'abord le micro.
- Michel ne parle jamais pendant que le micro est ouvert, ni par un service que l'utilisateur n'a pas
  accepté.
- Une action, un accord ou un envoi laisse une trace par `journal`, qui ne garde jamais un contenu privé
  tel quel : le passer dans `content`. Rien ne relit le journal pour décider.
- Un texte affiché passe par `t(…)`, pour être traduit.

## Ajouter une règle

Dans `rules.py`, ajoute à `_RULES` une gravité, un motif et une raison lisible. Ajoute
ensuite dans `tests/test_rules.py` une commande à repérer et une commande ordinaire
proche, qui ne doit pas l'être. Pour PowerShell et `cmd`, c'est `windows_rules.py` et
`tests/test_windows.py`.

Pour dire « puis, plus loin sur la ligne », écris « … » et non `.*` : l'analyse reste rapide
même sur un texte piégé. [patterns.py](patterns.py) explique aussi « ‹;&› » et « ¶ ». Puis :

```bash
make tests
make lint
```

## Avant de commiter

`make hooks`, une seule fois, installe les contrôles faits à chaque commit : format et
lint (ruff), types (ty), code mort (vulture), secrets (gitleaks) et message de commit
(`feat: …`, `fix: …`, `docs: …`). Ruff corrige seul ce qu'il peut : ajoute alors les
fichiers corrigés avec `git add`, puis recommence le commit.

`make lint` les lance sur tout le dépôt. La CI refait ces contrôles, plus les tests.
