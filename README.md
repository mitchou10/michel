# Mattermost Bot

## Présentation

Ce projet est un **bot Mattermost** écrit en Python, conçu pour enrichir vos canaux avec des fonctionnalités avancées :  
- **Visualisation des statistiques Matomo** directement dans Mattermost
- **Interaction avec des services d’IA** (fonctionnalités à venir)

Le bot est pensé pour être extensible et s’intégrer facilement à d’autres services.

---
### Démarrer
Créer un fichier `.env` à partir de `.env.example`.

```bash
uv sync
```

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

## Organisation du projet

```bash
.
├── Dockerfiles
│   ├── api
│   ├── lib-js
│   └── services
│       └── bots
│           └── mattermost
├── services
│   ├── agents
│   ├── backend
│   │   └── routes
│   ├── bots
│   │   └── mattermost
│   │       ├── plugins
│   │       ├── prompts
│   │       ├── registry
│   │       └── utils
│   ├── clients
│   │   ├── grist
│   │   └── new-matomo
│   ├── commands
│   │   └── registry
│   ├── database
│   │   ├── connector
│   │   └── schemas
│   │       ├── documents
│   │       └── knowledge
│   ├── frontend
│   │   └── lib-js
│   │       ├── e2e
│   │       ├── public
│   │       └── src
│   │           ├── components
│   │           │   └── chat
│   │           ├── composables
│   │           ├── router
│   │           └── views
│   └── tools
│       └── rag
└── tests
    ├── commands
    ├── services
    │   └── database
    │       ├── connector
    │       └── schemas
    │           └── documents
    └── tools
        └── rag
```