FROM python:3.11-slim

WORKDIR /app

# Dépendances système
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir --timeout=180 -r requirements.txt

# Code source — copié directement dans /app pour que les imports relatifs fonctionnent
# (from agents.crew import ..., from governance.logger import ...)
COPY app/ .

# Dossiers attendus par l'app
RUN mkdir -p /app/logs /app/chroma_data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
