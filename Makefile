SHELL := /bin/bash

# Auto-load .env for make targets (local only; .env is gitignored)
ifneq (,$(wildcard .env))
  include .env
  export
endif

VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
STREAMLIT := $(VENV)/bin/streamlit

.DEFAULT_GOAL := help

help: ## Show available targets
	@echo ""
	@echo "Targets:"
	@grep -E '^[a-zA-Z0-9_-]+:.*##' Makefile | awk 'BEGIN {FS=":.*## "}; {printf "  %-18s %s\n", $$1, $$2}'
	@echo ""

venv: ## Create local virtualenv (.venv)
	@test -d "$(VENV)" || python3 -m venv "$(VENV)"
	@echo "Venv: $(VENV)"

install: venv ## Install Python deps into .venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

check-env: ## Check required environment variables are present (does not print secrets)
	@$(PY) -c 'import os,sys; req=["SCYLLA_HOSTS","SCYLLA_PORT","SCYLLA_USERNAME","SCYLLA_PASSWORD","AWS_REGION","S3_BUCKET"]; miss=[k for k in req if not os.getenv(k)]; print("Missing env vars: "+", ".join(miss)+"\nTip: cp .env.example .env and fill values.") if miss else print("Env OK (required keys present)."); sys.exit(1 if miss else 0)'

connect: install ## Connectivity check to ScyllaDB
	$(PY) -m scripts.connect_check

reset: install ## (DESTRUCTIVE) Drop & recreate schema
	$(PY) -m scripts.reset_db

smoke: install ## Run vector smoke test
	$(PY) -m scripts.vector_smoke_test

fetch: install ## Fetch demo images from Unsplash into data/ (optional)
	$(PY) -m scripts.fetch_images_unsplash

ingest: install ## Upload images to S3 and ingest into ScyllaDB
	$(PY) -m scripts.ingest

app: install ## Run Streamlit UI
	$(STREAMLIT) run app/streamlit_app.py

search: install ## CLI search: make search Q="black hoodie" K=5
	@test -n "$(Q)" || (echo 'Set Q="black hoodie" (example).'; exit 1)
	@test -n "$(K)" || (echo 'Set K=5 (example).'; exit 1)
	DEMO_QUERY="$(Q)" DEMO_TOPK="$(K)" $(PY) -m scripts.cli_search

demo: reset ingest ## One-command demo pipeline: reset schema + ingest
	@echo "Done. Now run: make app"
