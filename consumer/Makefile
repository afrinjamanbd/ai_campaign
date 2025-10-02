.PHONY: help install dev-install test lint format clean docker-build docker-up docker-down run deploy

# Variables
PYTHON := python3
PIP := pip3
DOCKER_COMPOSE := docker-compose
IMAGE_NAME := session-aggregator
ECR_REPO := session-aggregator

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Session Aggregator Service - Available Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

install: ## Install production dependencies
	@echo "$(BLUE)Installing production dependencies...$(NC)"
	$(PIP) install -r requirements.txt

dev-install: ## Install development dependencies
	@echo "$(BLUE)Installing development dependencies...$(NC)"
	$(PIP) install -r requirements.txt
	$(PIP) install pytest pytest-asyncio pytest-cov httpx

setup: ## Initial project setup
	@echo "$(BLUE)Setting up project...$(NC)"
	cp .env.example .env
	@echo "$(GREEN)✓ Created .env file. Please update with your configuration.$(NC)"
	$(MAKE) dev-install

test: ## Run tests
	@echo "$(BLUE)Running tests...$(NC)"
	pytest

test-unit: ## Run unit tests only
	@echo "$(BLUE)Running unit tests...$(NC)"
	pytest -m unit

test-integration: ## Run integration tests only
	@echo "$(BLUE)Running integration tests...$(NC)"
	pytest -m integration

test-coverage: ## Run tests with coverage report
	@echo "$(BLUE)Running tests with coverage...$(NC)"
	pytest --cov=app --cov-report=html --cov-report=term

lint: ## Run linting
	@echo "$(BLUE)Running linters...$(NC)"
	$(PYTHON) -m flake8 app/
	$(PYTHON) -m mypy app/

format: ## Format code with black
	@echo "$(BLUE)Formatting code...$(NC)"
	$(PYTHON) -m black app/
	$(PYTHON) -m isort app/

format-check: ## Check code formatting
	@echo "$(BLUE)Checking code formatting...$(NC)"
	$(PYTHON) -m black --check app/
	$(PYTHON) -m isort --check-only app/

clean: ## Clean up generated files
	@echo "$(BLUE)Cleaning up...$(NC)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.log" -delete
	rm -rf .pytest_cache htmlcov .coverage .mypy_cache
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

run: ## Run the application locally
	@echo "$(BLUE)Starting application...$(NC)"
	uvicorn main:app --reload --host 0.0.0.0 --port 8000

docker-build: ## Build Docker image
	@echo "$(BLUE)Building Docker image...$(NC)"
	docker build -t $(IMAGE_NAME):latest .
	@echo "$(GREEN)✓ Docker image built successfully$(NC)"

docker-up: ## Start Docker containers
	@echo "$(BLUE)Starting Docker containers...$(NC)"
	$(DOCKER_COMPOSE) up -d
	@echo "$(GREEN)✓ Containers started$(NC)"
	@echo "$(YELLOW)API:               http://localhost:8000$(NC)"
	@echo "$(YELLOW)Redis Commander:   http://localhost:8081$(NC)"

docker-down: ## Stop Docker containers
	@echo "$(BLUE)Stopping Docker containers...$(NC)"
	$(DOCKER_COMPOSE) down
	@echo "$(GREEN)✓ Containers stopped$(NC)"

docker-logs: ## View Docker logs
	$(DOCKER_COMPOSE) logs -f

docker-restart: ## Restart Docker containers
	@echo "$(BLUE)Restarting Docker containers...$(NC)"
	$(DOCKER_COMPOSE) restart
	@echo "$(GREEN)✓ Containers restarted$(NC)"

docker-clean: ## Remove Docker containers and volumes
	@echo "$(BLUE)Cleaning Docker resources...$(NC)"
	$(DOCKER_COMPOSE) down -v
	docker rmi $(IMAGE_NAME):latest 2>/dev/null || true
	@echo "$(GREEN)✓ Docker cleanup complete$(NC)"

test-webhook: ## Test webhook endpoint
	@echo "$(BLUE)Testing webhook endpoint...$(NC)"
	$(PYTHON) scripts/test_webhook.py

test-webhook-interactive: ## Test webhook in interactive mode
	@echo "$(BLUE)Starting interactive webhook testing...$(NC)"
	$(PYTHON) scripts/test_webhook.py --mode interactive

health-check: ## Check service health
	@echo "$(BLUE)Checking service health...$(NC)"
	@curl -s http://localhost:8000/health | jq . || echo "Service not responding"

redis-cli: ## Connect to Redis CLI
	@echo "$(BLUE)Connecting to Redis...$(NC)"
	docker exec -it redis-cache redis-cli

ecr-login: ## Login to AWS ECR
	@echo "$(BLUE)Logging in to AWS ECR...$(NC)"
	aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $$(aws sts get-caller-identity --query Account --output text).dkr.ecr.us-east-1.amazonaws.com

ecr-push: ## Build and push to ECR
	@echo "$(BLUE)Building and pushing to ECR...$(NC)"
	chmod +x scripts/build_and_push.sh
	./scripts/build_and_push.sh

deploy-lambda: ## Deploy Lambda function
	@echo "$(BLUE)Deploying Lambda function...$(NC)"
	chmod +x scripts/deploy_lambda.sh
	./scripts/deploy_lambda.sh

check-env: ## Check environment configuration
	@echo "$(BLUE)Checking environment configuration...$(NC)"
	@if [ -f .env ]; then \
		echo "$(GREEN)✓ .env file exists$(NC)"; \
	else \
		echo "$(YELLOW)⚠ .env file not found. Run 'make setup'$(NC)"; \
	fi

validate: ## Validate code quality
	@echo "$(BLUE)Validating code...$(NC)"
	$(MAKE) format-check
	$(MAKE) lint
	$(MAKE) test
	@echo "$(GREEN)✓ Validation complete$(NC)"

ci: ## Run CI pipeline locally
	@echo "$(BLUE)Running CI pipeline...$(NC)"
	$(MAKE) clean
	$(MAKE) install
	$(MAKE) lint
	$(MAKE) test-coverage
	@echo "$(GREEN)✓ CI pipeline complete$(NC)"

dev: ## Start development environment
	@echo "$(BLUE)Starting development environment...$(NC)"
	$(MAKE) docker-up
	@echo "$(GREEN)✓ Development environment ready$(NC)"
	@echo ""
	@echo "$(YELLOW)Next steps:$(NC)"
	@echo "  1. Edit code in app/"
	@echo "  2. Run 'make test' to verify changes"
	@echo "  3. Run 'make test-webhook' to test endpoints"

stop: ## Stop all services
	@echo "$(BLUE)Stopping all services...$(NC)"
	$(MAKE) docker-down

all: clean install test docker-build ## Run full build pipeline

.DEFAULT_GOAL := help