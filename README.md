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

## Vue d'ensemble

```bash
.
├── .env.example
├── .github
├── .gitignore
├── .vscode
├── apps
│   ├── .python-version
│   ├── .ruff_cache
│   ├── api
│   ├── clients
│   ├── commands
│   ├── lib-js
│   ├── Makefile
│   ├── pyproject.toml
│   ├── services
│   ├── src
│   ├── tests
│   ├── tools
│   └── uv.lock
├── docker-compose.yml
├── Dockerfile
├── Dockerfiles
├── GEMINI.md
└── README.md
```