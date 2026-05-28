# 🏋️ MuscuAuto — Agent IA de Planification Gym

> Agent IA multi-agents qui génère un **planning d'entraînement hebdomadaire personnalisé** et un **résumé de semaine exportable en PDF**.  
> 100% local — aucune donnée n'est envoyée sur internet.

---

## Ce que fait l'application

Tu remplis ton profil (âge, poids, objectif, niveau, équipement disponible) et l'appli génère automatiquement :

- 🏋️ **Planning gym 7 jours** — exercices détaillés par groupe musculaire, séries, répétitions, temps de repos, conseil technique du jour
- 📅 **Résumé de semaine** — bilan global, points clés, objectifs mesurables, conseils de progression
- 📄 **Export PDF** — document complet prêt à imprimer
- 💬 **Chat IA** — pose des questions sur les exercices, la musculation, la récupération

---

## Prérequis

Avant de commencer, installe les outils suivants :

### 1. Ollama — le moteur IA local

Télécharge et installe Ollama depuis **https://ollama.com**

Puis télécharge les 2 modèles nécessaires (à faire une seule fois) :

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

> **Note :** `llama3.2` (~2 GB) est le LLM qui génère le planning. `nomic-embed-text` (~270 MB) est utilisé pour la recherche dans la base de connaissances.

### 2. Docker Desktop *(recommandé)*

Télécharge Docker Desktop depuis **https://www.docker.com/products/docker-desktop**

> Si tu ne veux pas utiliser Docker, voir la section [Lancement local sans Docker](#-lancement-local-sans-docker).

---

## 🚀 Démarrage rapide avec Docker

> **C'est la méthode recommandée.** Une seule commande suffit.

### Étape 1 — Cloner le projet

```bash
git clone <url-du-repo>
cd MuscuAuto
```

### Étape 2 — Lancer tous les services

```bash
docker compose up -d --build
```

La première fois, ça peut prendre **2-5 minutes** (téléchargement des images Docker + installation des dépendances Python).

### Étape 3 — Ouvrir l'application

Une fois les conteneurs démarrés, ouvre ton navigateur sur :

👉 **http://localhost:8501**

> **Comment savoir quand c'est prêt ?**  
> Lance `docker compose logs backend` et attends de voir la ligne :  
> `Application startup complete.`

---

## 📱 Comment utiliser l'application

### 1. Remplir ton profil *(barre latérale gauche)*

| Champ | Description |
|---|---|
| Prénom | Ton prénom |
| Âge | Entre 16 et 80 ans |
| Poids (kg) | Ton poids actuel |
| Taille (cm) | Ta taille |
| Objectif | Perte de poids / Prise de masse / Endurance / Maintien |
| Niveau | Débutant / Intermédiaire / Avancé |
| Séances/semaine | Entre 2 et 6 jours |
| Équipement | Sélectionne ce dont tu disposes |

### 2. Générer le planning

- Clique sur l'onglet **🚀 Générer**
- Clique sur le bouton **"Générer mon planning"**
- Attends **2 à 8 minutes** — les agents IA travaillent en séquence

> ⏳ C'est normal que ça prenne du temps : l'IA tourne entièrement sur ta machine.

### 3. Consulter les résultats

- **🏋️ Planning Gym** — cartes détaillées par jour (lundi → dimanche)
- **📅 Résumé Semaine** — bilan, objectifs, conseils de progression
- **📄 Générer le PDF** — exporte tout en un seul document

### 4. Poser des questions

- **💬 Chat IA** — pose des questions sur les exercices, les groupes musculaires, la récupération physique
- Le chat répond **uniquement** à partir de la base de connaissances fitness intégrée

---

## 🖥️ Lancement local sans Docker

Si tu préfères lancer le projet directement sur ta machine (sans Docker) :

### Terminal 1 — Backend

```bash
# Depuis la racine du projet
cd backend
pip install -r requirements.txt

cd app
cp .env.local .env        # Windows : copy .env.local .env

python -m uvicorn main:app --reload --port 8000
```

### Terminal 2 — Frontend

```bash
# Depuis la racine du projet
cd frontend
pip install -r requirements.txt

python -m streamlit run app.py
```

> **Prérequis supplémentaire en local :** Python 3.11 ou supérieur  
> Télécharge Python depuis https://www.python.org/downloads/

---

## URLs des services

| Service | URL | Description |
|---|---|---|
| 🖥️ Interface utilisateur | http://localhost:8501 | Application Streamlit |
| ⚙️ API Backend | http://localhost:8000 | FastAPI |
| 📖 Documentation API | http://localhost:8000/docs | Swagger UI interactif |
| 🗄️ ChromaDB | http://localhost:8001 | Base vectorielle (debug) |

---

## ⚙️ Configuration

### Fichier `.env` (racine du projet)

Ce fichier est utilisé par Docker Compose. Il est créé automatiquement depuis `.env.example` si absent.

```env
# URL d'Ollama
# Windows / Mac Docker Desktop : laisser tel quel
OLLAMA_BASE_URL=http://host.docker.internal:11434
# Linux : remplacer par http://172.17.0.1:11434

OLLAMA_MODEL=llama3.2           # Modèle LLM
EMBED_MODEL=nomic-embed-text    # Modèle d'embeddings
OPENAI_API_KEY=NA               # Requis par CrewAI (ne pas modifier)
```

### Changer de modèle LLM

Tu peux utiliser un modèle plus léger ou plus puissant :

```bash
# Télécharger un autre modèle
ollama pull llama3.2:1b     # Plus rapide, moins précis (1.5 GB)
ollama pull mistral         # Plus précis, plus lent (5 GB)

# Puis modifier .env
OLLAMA_MODEL=mistral
```

| Modèle | RAM requise | Vitesse | Qualité |
|---|---|---|---|
| `llama3.2:1b` | ~1.5 GB | ⚡⚡⚡ | ★★☆ |
| `llama3.2` *(défaut)* | ~2 GB | ⚡⚡ | ★★★ |
| `mistral` | ~5 GB | ⚡ | ★★★★ |
| `gemma3` | ~3 GB | ⚡⚡ | ★★★ |

---

## 🔧 Dépannage

### Ollama non accessible

```bash
# Vérifier qu'Ollama tourne
ollama list

# Si rien ne s'affiche, relancer Ollama (depuis l'app de bureau)
# ou en ligne de commande :
ollama serve
```

### Les modèles sont manquants

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

### Le backend ne démarre pas

```bash
# Voir les logs du backend
docker compose logs backend

# Vérifier la santé des services
docker compose ps
```

### Génération très lente (> 10 min)

- Vérifie qu'Ollama utilise bien le GPU : `ollama ps`
- Essaie un modèle plus léger : `OLLAMA_MODEL=llama3.2:1b` dans `.env`
- Assure-toi qu'aucune autre appli ne consomme la RAM/GPU

### Le frontend dit "Impossible de contacter le backend"

```bash
# Vérifier que le backend est healthy
curl http://localhost:8000/health

# Attendre que le backend ait fini son démarrage (~90 secondes)
docker compose logs -f backend
```

### ChromaDB : erreur "Not Found" ou version mismatch

```bash
# Supprimer les données et relancer
docker compose down -v
docker compose up -d --build
```

### PDF : caractères manquants ou erreur d'encodage

Le PDF utilise l'encodage Latin-1 (ISO-8859-1). Les emojis et certains caractères spéciaux sont automatiquement supprimés — c'est normal.

### Réindexer la base de connaissances

Si tu modifies le fichier `data/fitness/exercises.md` :

```bash
curl -X POST http://localhost:8000/index
```

Ou depuis l'onglet **📊 Audit** dans l'interface.

---

## 🗂️ Structure du projet

```
MuscuAuto/
│
├── frontend/
│   ├── app.py                  # Interface Streamlit (5 onglets)
│   ├── requirements.txt
│   └── Dockerfile
│
├── backend/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── app/
│       ├── main.py             # API FastAPI (routes HTTP)
│       ├── .env                # Config en local
│       ├── .env.local          # Template pour lancement local
│       │
│       ├── agents/
│       │   └── crew.py         # 2 agents CrewAI + logique de génération
│       │
│       ├── models/
│       │   └── schemas.py      # Schémas Pydantic (validation)
│       │
│       ├── tools/
│       │   └── rag_tool.py     # Outil knowledge_search pour les agents
│       │
│       ├── rag/
│       │   └── vectorstore.py  # ChromaDB : indexation + recherche
│       │
│       └── governance/
│           └── logger.py       # Logs applicatifs + audit trail JSONL
│
├── data/
│   └── fitness/
│       └── exercises.md        # Base de connaissances (exercices, programmes)
│
├── logs/
│   ├── app.log                 # Logs applicatifs
│   └── audit.jsonl             # Audit trail (une ligne JSON par action)
│
├── docs/
│   └── TECHNICAL_DOCUMENTATION.md
│
├── docker-compose.yml          # Orchestration 3 services
├── .env                        # Config Docker (depuis .env.example)
├── .env.example                # Template de config
└── Makefile                    # Commandes utilitaires
```

---

## 📋 Commandes utiles

### Docker

```bash
docker compose up -d --build    # Démarrer (rebuild les images)
docker compose up -d            # Démarrer (sans rebuild)
docker compose down             # Arrêter
docker compose down -v          # Arrêter + supprimer les volumes
docker compose logs -f          # Voir les logs en temps réel
docker compose logs backend     # Logs du backend uniquement
docker compose ps               # État des conteneurs
```

### Makefile *(si Make est installé)*

```bash
make run      # Pull modèles Ollama + build + up
make stop     # Arrête tous les services
make build    # Rebuild les images sans cache
make clean    # Supprime conteneurs, volumes et images
make logs     # Logs en temps réel
make test     # Teste la santé des services
```

---

## 🏗️ Architecture technique

```
[Streamlit :8501]  ──POST /plan──►  [FastAPI :8000]
                                          │
                             ┌────────────┴────────────┐
                             ▼                         ▼
                      FitnessAgent              PlannerAgent
                    "Coach Sportif"           "Coordinateur"
                       (CrewAI)                 (CrewAI)
                             │                         │
                             └────────────┬────────────┘
                                          │
                          ┌───────────────┼───────────────┐
                          ▼               ▼               ▼
                    Ollama LLM      ChromaDB RAG     Audit Logger
                   (llama3.2)     (vectorstore)     (JSONL logs)
```

**Flux de génération :**

1. L'utilisateur remplit son profil et clique "Générer"
2. Le frontend envoie le profil au backend (`POST /plan`)
3. **Agent 1 — Coach Sportif** : recherche des exercices dans ChromaDB via `knowledge_search`, puis génère le planning jour par jour
4. **Agent 2 — Coordinateur** : lit le planning de l'Agent 1, produit le résumé de semaine avec bilan et objectifs
5. Le résultat est retourné au frontend et affiché sous forme de cartes + PDF exportable

---

## 🔌 API Reference

### `GET /health`

Vérifie que le service est opérationnel.

```json
{
  "status": "ok",
  "service": "MuscuAuto Backend",
  "timestamp": "2026-05-28T00:22:33Z",
  "ollama_model": "llama3.2",
  "chroma_documents": 89
}
```

### `POST /plan`

Génère un planning hebdomadaire complet.

**Corps de la requête :**

```json
{
  "profile": {
    "name": "Alex",
    "age": 25,
    "weight_kg": 75.0,
    "height_cm": 175.0,
    "fitness_goal": "prise_de_masse",
    "fitness_level": "intermediaire",
    "gym_days_per_week": 4,
    "available_equipment": ["haltères", "barres olympiques", "machines guidées"]
  }
}
```

**Valeurs acceptées :**

| Champ | Valeurs possibles |
|---|---|
| `fitness_goal` | `perte_de_poids` · `prise_de_masse` · `endurance` · `maintien` |
| `fitness_level` | `debutant` · `intermediaire` · `avance` |
| `gym_days_per_week` | entier de `2` à `6` |

**Réponse :**

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "workout_plan": "## Lundi — Pectoraux & Triceps\n\n**Échauffement**...",
  "weekly_summary": "## Récapitulatif de Semaine\n\n| Jour | Séance |...",
  "generated_at": "2026-05-28T00:33:12Z"
}
```

### `POST /chat`

Pose une question à l'assistant fitness.

```json
{
  "message": "Comment bien exécuter le squat ?",
  "session_id": "mon-session-id",
  "history": []
}
```

### `POST /index`

Réindexe la base de connaissances (utile après modification de `data/fitness/exercises.md`).

### `GET /logs?limit=50`

Retourne les dernières entrées de l'audit trail.

---

## 📄 Licence

Projet réalisé dans le cadre du **Module 11 — AI Agent Lab**, Ynov Campus B3.
