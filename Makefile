.PHONY: run stop build clean logs test help

help:
	@echo "MuscuAuto - Agent IA Fitness & Nutrition"
	@echo ""
	@echo "  make run     - Lance tous les services (Docker)"
	@echo "  make stop    - Arrête tous les services"
	@echo "  make build   - Rebuild les images Docker"
	@echo "  make clean   - Supprime les conteneurs et volumes"
	@echo "  make logs    - Affiche les logs en temps réel"
	@echo "  make test    - Teste la santé des services"

run:
	@echo "Vérification d'Ollama..."
	@ollama list | grep llama3.2 || (echo "Téléchargement de llama3.2..." && ollama pull llama3.2)
	@ollama list | grep nomic-embed-text || (echo "Téléchargement de nomic-embed-text..." && ollama pull nomic-embed-text)
	@cp -n .env.example .env 2>/dev/null || true
	docker compose up -d --build
	@echo ""
	@echo "Services démarrés:"
	@echo "  Frontend  → http://localhost:8501"
	@echo "  Backend   → http://localhost:8000"
	@echo "  ChromaDB  → http://localhost:8001"

stop:
	docker compose down

build:
	docker compose build --no-cache

clean:
	docker compose down -v --remove-orphans
	docker image rm muscuauto_backend muscuauto_frontend 2>/dev/null || true

logs:
	docker compose logs -f

test:
	@echo "Test Backend health..."
	@curl -s http://localhost:8000/health | python -m json.tool
	@echo ""
	@echo "Test ChromaDB..."
	@curl -s http://localhost:8001/api/v1/heartbeat
