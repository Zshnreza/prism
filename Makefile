# Prism — developer task runner. Run `make help` for the menu.
.DEFAULT_GOAL := help
SHELL := /bin/bash

GATEWAY := gateway

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

.PHONY: install
install: ## Install the gateway with dev dependencies (editable)
	cd $(GATEWAY) && pip install -e ".[dev]"

.PHONY: dev
dev: ## Run the gateway with hot reload on :8000
	cd $(GATEWAY) && prism serve --reload

.PHONY: test
test: ## Run the test suite
	cd $(GATEWAY) && pytest

.PHONY: cov
cov: ## Run tests with coverage
	cd $(GATEWAY) && pytest --cov=prism --cov-report=term-missing

.PHONY: lint
lint: ## Lint with ruff
	cd $(GATEWAY) && ruff check .

.PHONY: format
format: ## Auto-format + fix with ruff
	cd $(GATEWAY) && ruff format . && ruff check . --fix

.PHONY: typecheck
typecheck: ## Static type check with mypy
	cd $(GATEWAY) && mypy prism

.PHONY: check
check: lint typecheck test ## Run the full local CI gate

.PHONY: up
up: ## Bring up the full stack (gateway + postgres + redis + dashboard)
	docker compose up --build

.PHONY: down
down: ## Tear down the stack
	docker compose down

.PHONY: dashboard
dashboard: ## Run the dashboard dev server on :3000
	cd dashboard && npm install && npm run dev

.PHONY: clean
clean: ## Remove caches and build artifacts
	find . -type d -name __pycache__ -prune -exec rm -rf {} + ; \
	rm -rf $(GATEWAY)/.pytest_cache $(GATEWAY)/.ruff_cache $(GATEWAY)/.mypy_cache $(GATEWAY)/*.db
