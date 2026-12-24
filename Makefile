.DEFAULT_GOAL := help
.PHONY: help install install-uv hooks lint tests app bar bar-install bar-remove shortcut screenshots langue demo clean

help: ## Affiche l'aide
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

install: install-uv ## Installe l'environnement de développement
	uv sync --group test --group lint

hooks: install ## Installe les contrôles faits à chaque commit
	uvx pre-commit install --install-hooks

lint: install ## Lance tous les contrôles sur tout le dépôt
	uvx pre-commit run --all-files

tests: install ## Lance les tests
	uv run pytest --cov=michel --cov-report=term-missing tests

app: ## Ouvre la fenêtre de bureau (GTK du système)
	/usr/bin/python3 -m michel.app

bar: ## Ouvre ou ferme la barre d'assistance
	GSK_RENDERER=cairo /usr/bin/python3 -m michel.app --bar

bar-install: ## Lance Michel avec la session et ajoute Super+J
	/usr/bin/python3 -m michel.setup

bar-remove: ## Retire le lancement automatique et le raccourci
	/usr/bin/python3 -m michel.setup --remove

shortcut: ## Ajoute Michel au menu des applications
	@mkdir -p $(HOME)/.local/share/applications
	@printf '[Desktop Entry]\nType=Application\nName=Michel\nComment=Assistant de confiance\nExec=/usr/bin/python3 -m michel.app\nPath=%s\nIcon=security-medium\nCategories=Utility;\n' "$(CURDIR)" > $(HOME)/.local/share/applications/io.github.mitchou10.Michel.desktop

screenshots: ## Refait les captures de docs/images
	/usr/bin/python3 tools/screenshots.py

langue: ## Crée ou complète une langue : make langue CODE=es
	python3 tools/translate.py $(CODE)

demo: ## Montre le rendu terminal
	uv run michel history
	uv run michel show 2

clean: ## Nettoie les caches
	rm -rf .pytest_cache .ruff_cache
	find michel tests -name __pycache__ -exec rm -rf {} +

install-uv: ## Installe uv si absent
	@command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | sh
