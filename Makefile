APP_DIR := $(dir $(lastword $(MAKEFILE_LIST)))app

.PHONY: sync
sync:
	@cd $(APP_DIR) && uv sync --all-packages
	@cd $(APP_DIR) && uv run pre-commit install

.PHONY: upgrade-packages
upgrade-packages:
	@cd $(APP_DIR) && uv sync -U --all-packages
	@cd $(APP_DIR) && uv run pre-commit install

.PHONY: lint
lint: sync
	@cd $(APP_DIR) && uv run pre-commit run -a
	@cd $(APP_DIR) && uv run manage.py check

.PHONY: makemigrations
makemigrations: sync
	@cd $(APP_DIR) && uv run manage.py makemigrations

.PHONY: migrate
migrate: makemigrations
	@cd $(APP_DIR) && uv run manage.py migrate

.PHONY: collectstatic
collectstatic: sync
	@cd $(APP_DIR) && uv run manage.py collectstatic --no-input

.PHONY: run
run: sync
	@cd $(APP_DIR) && uv run manage.py runserver

.PHONY: docker-up
docker-up:
	@docker compose up -d --build

.PHONY: docker-db
docker-db:
	@docker compose up -d --build --wait postgres_db valkey

.PHONY: docker-down
docker-down:
	@docker compose down

.PHONY: docker-clean
docker-clean: docker-down
	@docker compose down --remove-orphans -v --rmi all

.PHONY: test
test: docker-db collectstatic
	@cd $(APP_DIR) && uv run pytest

.PHONY: test-cov
test-cov: docker-db collectstatic
	@cd $(APP_DIR) && uv run pytest --cov=. --cov-report=term-missing

.PHONY: clean
clean:
	@rm -rf .ruff_cache $(APP_DIR)/.ruff_cache $(APP_DIR)/.pytest_cache $(APP_DIR)/.coverage $(APP_DIR)/staticfiles
	@find $(APP_DIR) -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find $(APP_DIR) -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
