# Raccourcis : `make aide` pour la liste. Chaque cible appelle la CLI via uv.
.PHONY: aide installer telecharger staging crm transformer evaluer contrat exporter tout tests lint

DEP ?=
ARGS = $(if $(DEP),--departement $(DEP),)

aide:            ## affiche cette aide
	@grep -E '^[a-z]+:.*##' Makefile | sed 's/:.*##/ →/'

installer:       ## crée l'environnement (.venv) depuis uv.lock
	uv sync

telecharger:     ## étape 1 — télécharge les stocks SIRENE (~2,8 Go)
	uv run crm-sirene $(ARGS) telecharger

staging:         ## étape 2 — extrait le département (DEP=92 par défaut)
	uv run crm-sirene $(ARGS) staging

crm:             ## étape 3 — génère le CRM synthétique
	uv run crm-sirene $(ARGS) crm

transformer:     ## étape 4 — nettoyage, rapprochement, marts
	uv run crm-sirene $(ARGS) transformer

evaluer:         ## étape 4 — précision/rappel du rapprochement
	uv run crm-sirene $(ARGS) evaluer

contrat:         ## étape 5 — valide le contrat ODCS
	uv run crm-sirene $(ARGS) contrat

exporter:        ## étape 7 — exporte pour Power BI (VERS=/mnt/c/... pour copier côté Windows)
	uv run crm-sirene $(ARGS) exporter $(if $(VERS),--vers $(VERS),)

tout:            ## étapes 2 à 7 d'un coup
	uv run crm-sirene $(ARGS) tout $(if $(VERS),--vers $(VERS),)

tests:           ## étape 6 — tests automatisés (sans réseau, sur données factices)
	uv run pytest

lint:            ## style et erreurs courantes
	uv run ruff check src tests
