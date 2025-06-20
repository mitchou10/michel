# Mattermost Bot

## Présentation

Ce projet est un **bot Mattermost** écrit en Python, conçu pour enrichir vos canaux avec des fonctionnalités avancées :  
- **Visualisation des statistiques Matomo** directement dans Mattermost
- **Interaction avec des services d’IA** (fonctionnalités à venir)

Le bot est pensé pour être extensible et s’intégrer facilement à d’autres services.

---

## Statistiques Matomo

Le bot permet d’interroger un service Matomo et d’afficher les statistiques de vos sites web, sans quitter Mattermost.

### Fonctionnement

1. **Lister les sites Matomo disponibles**  
   Envoyez la commande `/matomo` dans un canal :  
   → Le bot affiche la liste des sites suivis par Matomo (nom et URL).

2. **Afficher les statistiques d’un site**  
   Envoyez la commande `/matomo <id>` dans un canal :  
   → Le bot affiche les statistiques du jour pour le site sélectionné.

---

## Installation

1. **Cloner le dépôt**
   ```bash
   git clone <url-du-repo>
   cd bot-mattermost
   ```

2. **Configurer les variables d’environnement**  
   Créez un fichier `.env` à la racine avec :
   ```
   MM_URL=https://votre.mattermost.com
   MM_TOKEN=<votre_token_bot>
   MATOMO_SITE_URL=https://votre.matomo.com
   MATOMO_SITE_ID=<id_site_par_défaut>
   ```

3. **Installer les dépendances**
   ```bash
   uv sync --no-cache
   ```

4. **Lancer le bot**
   ```bash
   uv run python -m src.main
   ```
   ou via Docker.
  ```bash
  docker compose up -d
   ```

### Linter
```bash
uvx ruff check .
```

```bash
uvx ruff check . --fix
```

```bash
uvx ruff format
```

```bash
uvx ruff check . --fix && uvx ruff format
```
---

## Fonctionnalités à venir

- **Intégration de services d’IA (OpenAI, LangChain, etc.)**
- **Commandes personnalisées et automatisations**

---

## Contribution

Les contributions sont les bienvenues !  
N’hésitez pas à ouvrir une issue ou une pull request pour proposer des améliorations ou signaler un bug.

---

## Licence

Projet sous licence MIT.