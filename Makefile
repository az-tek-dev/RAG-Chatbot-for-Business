.PHONY: help install dev test lint format run docker-up docker-down seed

help:
	@echo "install    Install runtime dependencies"
	@echo "dev        Install runtime + development dependencies"
	@echo "run        Start the API and web UI"
	@echo "test       Run the test suite"
	@echo "lint       Run Ruff"
	@echo "format     Format with Ruff"
	@echo "seed       Load sample SaaS knowledge base documents"
	@echo "docker-up  Start the stack with Docker Compose"
	@echo "docker-down Stop the Docker Compose stack"

install:
	python -m pip install -r requirements.txt

dev:
	python -m pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest -q --cov=app --cov-report=term-missing

lint:
	ruff check app tests scripts

format:
	ruff format app tests scripts

seed:
	python scripts/seed_sample.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down
