PYTHONPATH=$(PWD)



.PHONY:  help

.DEFAULT_GOAL := help

help:
	@echo "Usage: make <command>"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-25s\033[0m %s\n", $$1, $$2}'

install: install-uv ## Installation de l'environnement pour du développement local (gestionnaire de dépendances)
	@if [ ! -d ".venv" ]; then \
		echo "Synchronisation des dépendances..."; \
		uv sync --group test --group ocr-backend --group ocr-service --group ocr-service-paddle; \
	else \
		echo "Dépendances déjà synchronisées (suppose .venv existant)"; \
	fi

install-uv: ## installation de uv (gestionnaire de dépendances)
	@if ! command -v uv >/dev/null 2>&1; then \
		echo "uv non trouvé, installation..."; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	else \
		echo "uv déjà installé"; \
	fi

lint: install ## Lint le code du dépôt
	uv run ruff check .


clean: ## Nettoyage du dépôt
	rm -rf __pycache__ .pytest_cache .ruff_cache .mypy_cache

test-src: install ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	PYTHONPATH=$(PWD) uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=./src tests/src

test-tools: install ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	PYTHONPATH=$(PWD) uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=./tools tests/tools


test-commands: install ## Lancer les tests du dépôt
	@echo "Lancement des tests..."
	PYTHONPATH=$(PWD) uv run pytest --cov-report=term-missing --cov-report=term-missing --cov=./commands tests/commands