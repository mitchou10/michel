# Ajouter une langue

Exemple avec l'espagnol, dont le code est `es` :

1. Lance `make langue CODE=es`. Le fichier `es.json` est créé, avec tous les textes.
2. Écris la traduction à droite de chaque texte français. [en.json](en.json) sert d'exemple.
3. Relance Michel : la langue apparaît dans les réglages.

```json
"Refuser": "Rechazar",
"{n} appels": "{n} llamadas",
```

Garde les mots entre accolades, comme `{n}` : Michel y place une valeur. Un texte laissé
vide s'affiche en anglais, tu peux donc traduire petit à petit.

## Les premières lignes

Elles commencent par `_`. Laissées vides, elles prennent leur valeur anglaise.

| Clé | Rôle | Exemple |
|---|---|---|
| `_name` | nom dans les réglages | `Español` |
| `_decimal`, `_thousands` | séparateurs des nombres | `,` et `.` |
| `_day`, `_date` | date courte et complète ([codes](https://docs.python.org/fr/3/library/datetime.html#format-codes)) | `%d/%m` et `%d/%m/%Y` |
| `_prompt` | langue demandée à l'IA | `Responde en español.` |
| `_words` | mots compris par la barre, en minuscules | `{"settings": ["ajustes"]}` |
| `_before`, `_after` | mots autour d'une question, comme « check … » et « … safe? » | `["revisa"]` et `["seguro"]` |
| `_yes`, `_no` | réponses à une demande d'accord dans la barre | `["sí"]` et `["no"]` |

Les clés de `_words` sont `hello`, `help`, `window`, `chats`, `settings`, `processes`, `usage` et
`clipboard`. Mets-y au moins les mots que tu cites dans le texte d'aide de la barre.

## Contrôler

`make langue` signale, pour chaque langue, les textes qui manquent, ceux qui ne servent plus
et les accolades oubliées. `make tests` refuse une langue incomplète.

## Quand un texte change dans le code

Le texte français est la clé. Dans le code, écris `t("Mon texte")`, ou `N("Mon texte")` s'il
est affiché plus tard avec `t`. Relance ensuite `make langue CODE=…` pour chaque langue : ce
qui est déjà traduit est gardé.
