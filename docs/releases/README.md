# Publier une version

Tout est automatique à partir des messages de commit. Il n'y a qu'à fusionner des PR.

| Branche | Produit | Exemple |
|---|---|---|
| `dev` | une préversion, pour essayer | `v0.2.0-rc` |
| `main` | une version stable | `v0.2.0` |

## Travailler

1. Pars de `dev` : `git switch dev && git pull && git switch -c feat/mon-idee`.
2. Ouvre une PR vers `dev`, puis fusionne-la.

## Publier

1. **Préversion.** Après chaque changement sur `dev`, une PR « chore: release dev » s'ouvre ou
   se met à jour, avec le numéro de version et le `CHANGELOG.md`. Fusionne-la : le tag et la
   préversion GitHub sont créés.
2. **Version stable.** Ouvre une PR de `dev` vers `main` et fusionne-la. Une PR
   « chore: release main » s'ouvre : fusionne-la aussi. `dev` est ensuite remise à jour toute
   seule ; fais `git switch dev && git pull --rebase`.

Ne change pas la version à la main dans `pyproject.toml`, `uv.lock` ou `michel/__init__.py` :
ces PR s'en chargent. C'est celle de `michel/__init__.py` que l'application affiche, en bas du
menu de la barre et des réglages. Garde le commentaire `x-release-please-version` à côté : sans
lui, elle ne suivrait plus.

## Les fichiers à installer

Après chaque version, le `.deb` pour Ubuntu, le `.dmg` pour Mac et le `.zip` pour Windows sont
construits puis joints à la release, sans rien faire. Le `.deb` est d'abord installé, ouvert et
retiré sur Ubuntu 26.04. Compte quelques minutes. Si cette étape échoue, la version existe quand
même : corrige, puis relance-la dans l'onglet Actions, « Ubuntu package », « macOS app » ou
« Windows app », « Run workflow », avec le numéro de la version, par exemple `v0.6.0`. Voir
[l'application Mac](../../packaging/macos/README.md) et
[l'application Windows](../../packaging/windows/README.md).

## Quel numéro ?

| Commit | Effet sur `0.2.0` |
|---|---|
| `fix: …` | `0.2.1` |
| `feat: …` | `0.3.0` |
| `feat!: …`, qui casse l'existant | `1.0.0` |
| `docs:`, `ci:`, `test:`, `chore:`… seuls | pas de nouvelle version |

## À savoir

- Le réglage est dans `.github/releases`, et les étapes dans
  [release.yml](../../.github/workflows/release.yml), avec les
  [workflows partagés](https://github.com/mitchou10/github-workflow).
- La CI ne se lance pas seule sur les PR de release : GitHub l'empêche pour les PR créées par
  un workflow. Ne la rends pas obligatoire sans ajouter une application GitHub ou un jeton.

---

[Sommaire](../README.md) · [Le code de Michel](../../michel/README.md)
