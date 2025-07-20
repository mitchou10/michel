PYTHONPATH=$(PWD)/packages/api


.PHONY:  help

.DEFAULT_GOAL := help

help:
	@echo "Usage: make <command>"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-25s\033[0m %s\n", $$1, $$2}'

init: ## init project
	@if [ ! -d "packages/api/.env" ]; then \
		echo "Création du fichier d'env de l'api (veuillez à renseigner les valeurs manquantes dans le fichier généré 'packages/api/.env')..."; \
		cp packages/api/.env.example packages/api/.env; \
	fi

install-uv: ## installation de uv (gestionnaire de dépendances)
	@if ! command -v uv >/dev/null 2>&1; then \
		echo "uv non trouvé, installation..."; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	else \
		echo "uv déjà installé"; \
	fi

install: install-uv ## Installation de l'environnement pour du développement local (gestionnaire de dépendances)
	@if [ ! -d "packages/api/.venv" ]; then \
		echo "Synchronisation des dépendances..."; \
		cd packages/api && uv sync --all-groups; \
	else \
		echo "Dépendances déjà synchronisées (suppose .venv existant)"; \
	fi

install-shared-command: install-uv
		@echo "Synchronisation des dépendances..."
		cd packages/ && uv sync --group test
test-shared-commands: install-shared-command ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	cd packages/ && PYTHONPATH=$(PWD)/packages uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=./shared/commands ../tests/shared/commands -v -s


install-shared-database: install-uv
		@echo "Synchronisation des dépendances..."
		cd packages/ && uv sync --group test --group shared-database
test-shared-databases: install-shared-database ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	cd packages/ && PYTHONPATH=$(PWD)/packages uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=./shared/database ../tests/shared/database -v -s


install-rag-core: install-uv
		@echo "Synchronisation des dépendances..."
		cd packages/ && uv sync --group test --group rag-core --group shared-database
test-rag-cores: install-rag-core ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	cd packages/ && PYTHONPATH=$(PWD)/packages uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=./rag/core ../tests/rag/core -v -s


install-rag-api: install-uv
		@echo "Synchronisation des dépendances..."
		cd packages/ && uv sync --group test --group rag-api --group rag-core --group shared-database
test-rag-api: install-rag-api ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	cd packages/ && PYTHONPATH=$(PWD)/packages uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=./rag/api ../tests/rag/api -v -s



lint: install ## Lint le code du dépôt
	cd packages/ && uv run ruff check .

clean: ## Nettoyage du dépôt
	find . -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete
	find . -type f \( -name '*.coverage' -o -name '*.pyo' \) -delete
	find . -type d -name '__pycache__' -exec rm -rf {} +
	find . -type d -name '.pytest_cache' -exec rm -rf {} +  # ex. .pytest_cache, .mypy_cache
	find . -type d -name '.mypy_cache' -exec rm -rf {} +
	find . -type d -name '.ruff_cache' -exec rm -rf {} +

tests: install ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	PYTHONPATH=$(PWD)/packages/api cd packages/api && uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=services tests/ -v -s

test-tools: install ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	PYTHONPATH=$(PWD)/packages/api cd packages/api && uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=tools tests/tools


docker-build: install ## Build des images Docker
	docker compose -f docker-compose.yml build --no-cache

docker-up: install docker-build ## Lancer les services Docker
	docker compose -f docker-compose.yml up -d

docker-down: ## Stopper les services Docker
	docker compose -f docker-compose.yml down
