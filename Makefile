.DEFAULT_GOAL := help

# Environment
VENV_BIN := .venv/bin/
PY := $(VENV_BIN)python
DJ := $(PY) manage.py
COMPILE := $(VENV_BIN)pip-compile --allow-unsafe

# Requirements
DEV := requirements/dev.in
LOCK := requirements/dev-macos.txt

.PHONY: help venv requirements requirements-check install sync upgrade
.PHONY: run shell migrations migrate test check
.PHONY: fix

fix: ## Corriger et formater automatiquement le code
	$(VENV_BIN)ruff check --fix .
	$(VENV_BIN)ruff format .

# Help
help: ## Afficher ce menu
	@printf '\n\033[1mBorneFamiliale\033[0m\n\n'
	@awk -F ':.*## ' '/^[a-zA-Z0-9_-]+:.*## / {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Django
run: ## Démarrer Django
	$(DJ) runserver

shell: ## Ouvrir le shell Django
	$(DJ) shell

migrations: ## Créer les migrations
	$(DJ) makemigrations

migrate: ## Appliquer les migrations
	$(DJ) migrate

# Tests
test: ## Exécuter les tests
	$(DJ) test $(TEST)

check: ## Vérifier le projet et lancer les tests
	$(PY) -m pip check
	$(DJ) check
	$(DJ) makemigrations --check --dry-run
	$(MAKE) test

# Dependencies
venv: ## Créer l'environnement virtuel (première installation)
	test -x $(PY) || python3.15 -m venv .venv
	$(PY) -m pip install pip-tools==7.7.0

requirements: $(LOCK) ## Générer les dépendances si nécessaire

$(LOCK): requirements/base.in $(DEV)
	$(COMPILE) --output-file=$@ $(DEV)

requirements-check: ## Simuler la synchronisation
	@output=$$($(VENV_BIN)pip-sync --dry-run $(LOCK) 2>&1); status=$$?; \
	printf '%s\n' "$$output"; \
	if [ $$status -eq 1 ] && printf '%s\n' "$$output" | grep -q '^Would '; then \
		echo "→ Différences ci-dessus : lancer make install ou make sync"; \
	else \
		exit $$status; \
	fi

install: ## Installer les versions verrouillées, sans rien désinstaller
	$(PY) -m pip install -r $(LOCK)

sync: ## Installer les versions verrouillées et DÉSINSTALLER le reste
	$(VENV_BIN)pip-sync $(LOCK)

upgrade: ## Recalculer les versions sans les installer
	$(COMPILE) --upgrade --output-file=$(LOCK) $(DEV)

.PHONY: lint format format-check coverage coverage-html hooks precommit quality

# Code quality
lint: ## Analyser le code
	$(VENV_BIN)ruff check .

format: ## Formater le code
	$(VENV_BIN)ruff format .

format-check: ## Vérifier le formatage
	$(VENV_BIN)ruff format --check .

# Coverage
coverage: ## Mesurer la couverture des tests
	$(PY) -m coverage run manage.py test
	$(PY) -m coverage report

coverage-html: coverage ## Générer le rapport HTML
	$(PY) -m coverage html

# Git hooks
hooks: ## Installer les hooks Git
	$(PY) -m pre_commit install

precommit: ## Vérifier tous les fichiers
	$(PY) -m pre_commit run --all-files

quality: lint format-check check ## Vérifier toute la qualité du projet