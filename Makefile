.PHONY: install dev test clean

install:
	cd apps/frontend && pnpm install
	cd apps/backend && pip install -r requirements.txt
	cd apps/model-service && pip install -r requirements.txt

dev:
	docker-compose -f infra/docker/docker-compose.yml up -d
	cd apps/backend && uvicorn app.main:app --reload &
	cd apps/frontend && pnpm dev

test:
	cd apps/backend && pytest
	cd apps/frontend && pnpm test

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
