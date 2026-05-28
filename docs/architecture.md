# Architecture MuscuAuto — Diagrammes

## 1. Diagramme de Use Case

```
┌──────────────────────────────────────────────────────────────┐
│                  Système MuscuAuto                           │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │           Cas d'Utilisation Principaux               │   │
│  │                                                      │   │
│  │  ◉ Saisir son profil utilisateur                    │   │
│  │  ◉ Générer un programme d'entraînement              │   │
│  │  ◉ Générer un plan alimentaire                      │   │
│  │  ◉ Consulter la synthèse hebdomadaire               │   │
│  │  ◉ Télécharger la liste de courses                  │   │
│  │  ◉ Dialoguer avec l'agent IA (chat)                 │   │
│  │  ◉ Consulter les logs d'audit                       │   │
│  │  ◉ Réindexer la base de connaissances               │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
└──────────────────────────────────────────────────────────────┘
          │
     [Utilisateur]
```

## 2. Diagramme d'Architecture Composants

```
┌─────────────────────────────────────────────────────────────────────┐
│                        HOST MACHINE                                  │
│  ┌─────────────┐                                                     │
│  │   Ollama    │  llama3.2 — LLM local (port 11434)                 │
│  └──────┬──────┘                                                     │
└─────────┼───────────────────────────────────────────────────────────┘
          │ HTTP API
          │ host.docker.internal:11434
┌─────────┼───────────────────────────────────────────────────────────┐
│         │            DOCKER NETWORK (muscuauto_net)                  │
│         │                                                            │
│  ┌──────▼──────────────────────────────────────────────────────┐   │
│  │                   FRONTEND — Streamlit :8501                 │   │
│  │                                                              │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │   │
│  │  │ Profil   │  │Planning  │  │ Nutrition│  │  Chat IA │   │   │
│  │  │Utilisat. │  │Semaine   │  │& Courses │  │  + Logs  │   │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │ HTTP REST                            │
│  ┌──────────────────────────▼───────────────────────────────────┐  │
│  │                   BACKEND — FastAPI :8000                    │  │
│  │                                                              │  │
│  │  ┌───────────────────────────────────────────────────────┐   │  │
│  │  │              ORCHESTRATEUR CrewAI                     │   │  │
│  │  │                                                       │   │  │
│  │  │  ┌──────────────┐  ┌───────────────┐  ┌─────────────┐ │   │  │
│  │  │  │ FitnessAgent │  │NutritionAgent │  │PlannerAgent │ │   │  │
│  │  │  │ Coach Sportif│  │ Nutritionniste│  │Coordinateur │ │   │  │
│  │  │  └──────┬───────┘  └───────┬───────┘  └──────┬──────┘ │   │  │
│  │  │         │                  │                 │        │   │  │
│  │  │  ┌──────▼──────────────────▼─────────────────▼──────┐ │   │  │
│  │  │  │               OUTILS (Tools)                     │ │   │  │
│  │  │  │  ┌────────────────┐  ┌────────────────────────┐  │ │   │  │
│  │  │  │  │calorie_calculator│  │ knowledge_search (RAG)│ │ │   │  │
│  │  │  │  │ (Mifflin-St Jeor)│  │ Recherche vectorielle │  │ │   │  │
│  │  │  │  └────────────────┘  └──────────┬─────────────┘   │ │   │  │
│  │  │  └──────────────────────────────────┼────────────────┘ │   │  │
│  │  └──────────────────────────────────────┼─────────────────┘   │  │
│  │                                          │                     │   │
│  │  ┌───────────────────────────────────────▼───────────────┐     │   │
│  │  │              MODULE RAG                                │    │   │
│  │  │  Ollama nomic-embed-text (via host.docker.internal)   │     │   │
│  │  │  Embeddings vectoriels (768 dims, cosine similarity)  │     │   │
│  │  └──────────────────────────┬─────────────────────────────┘    │   │
│  │                              │                                 │   │
│  │  ┌───────────────────────────▼───────────────────────────┐     │   │
│  │  │           GOUVERNANCE                                 │     │   │
│  │  │  - Logger structuré (app.log)                         │     │   │
│  │  │  - Audit trail (audit.jsonl)                          │     │   │
│  │  │  - Session tracking par UUID                          │     │   │
│  │  └───────────────────────────────────────────────────────┘     │   │
│  └────────────────────────────────────────────────────────────────┘   │
│                                                                       │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │              CHROMADB — Base Vectorielle :8001                 │   │
│  │  Collection: muscuauto_kb                                      │   │
│  │  Documents: exercises.md + nutrition_guide.md + recipes.md     │   │
│  │  Volume persistant: chromadb_data                              │   │
│  └────────────────────────────────────────────────────────────────┘   │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
```

## 3. Diagramme de Séquence — Génération de Planning

```
Utilisateur    Streamlit    FastAPI     CrewAI       Ollama     ChromaDB
    │              │           │           │            │           │
    │ 1. Submit    │           │           │            │           │
    │  profile     │           │           │            │           │
    ├─────────────►│           │           │            │           │
    │              │ 2. POST   │           │            │           │
    │              │  /plan    │           │            │           │
    │              ├──────────►│           │            │           │
    │              │           │ 3. Create │            │           │
    │              │           │  Crew     │            │           │
    │              │           ├──────────►│            │           │
    │              │           │           │ 4. Task 1  │           │
    │              │           │           │ FitnessAgent           │
    │              │           │           ├─────────────────────────►
    │              │           │           │ search("exercices")    │
    │              │           │           │◄─────────────────────────
    │              │           │           │  RAG Results           │
    │              │           │           ├───────────►│           │
    │              │           │           │ LLM invoke │           │
    │              │           │           │◄───────────│           │
    │              │           │           │ Workout Plan           │
    │              │           │           │                        │
    │              │           │           │ 5. Task 2              │
    │              │           │           │ NutritionAgent         │
    │              │           │           ├─────────────────────────►
    │              │           │           │ search("recettes")     │
    │              │           │           │◄─────────────────────────
    │              │           │           ├───────────►│           │
    │              │           │           │◄───────────│           │
    │              │           │           │ Meal Plan              │
    │              │           │           │                        │
    │              │           │           │ 6. Task 3              │
    │              │           │           │ PlannerAgent           │
    │              │           │           ├───────────►│           │
    │              │           │           │◄───────────│           │
    │              │           │           │ Synthesis              │
    │              │           │           │                        │
    │              │           │◄──────────│            │           │
    │              │           │ 7. Audit  │            │           │
    │              │           │  log      │            │           │
    │              │◄──────────│           │            │           │
    │              │ 8. Display│           │            │           │
    │◄─────────────│ planning  │           │            │           │
```

## 4. RAG Flow (Retrieval-Augmented Generation)

```
┌──────────────────────────────────────────────────────────────────┐
│                      Phase d'Indexation (startup)                │
│                                                                  │
│  data/fitness/exercises.md ──┐                                   │
│  data/nutrition/recipes.md ──┤──► Chunking (400 tokens)          │
│  data/nutrition/nutrition.md─┘       │                           │
│                                      ▼                           │
│                          SentenceTransformers                    │
│                          all-MiniLM-L6-v2                        │
│                          (384 dimensions)                        │
│                                      │                           │
│                                      ▼                           │
│                          ChromaDB (collection:                   │
│                          muscuauto_kb)                           │
│                          Cosine similarity index                 │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                  Phase de Requête (runtime)                      │
│                                                                  │
│  Agent Query: "exercices pectoraux débutant"                     │
│       │                                                          │
│       ▼                                                          │
│  Embedding de la requête (SentenceTransformers)                  │
│       │                                                          │
│       ▼                                                          │
│  Recherche top-K (k=4) dans ChromaDB                             │
│  (similarité cosinus)                                            │
│       │                                                          │
│       ▼                                                          │
│  Chunks pertinents récupérés                                     │
│       │                                                          │
│       ▼                                                          │
│  Contexte injecté dans le prompt Ollama                          │
│       │                                                          │
│       ▼                                                          │
│  Réponse générée et contextualisée                               │
└──────────────────────────────────────────────────────────────────┘
```

## 5. Stack Technique

| Composant | Technologie | Rôle |
|-----------|-------------|------|
| LLM | Ollama (llama3.2) | Génération de texte — 100% local |
| Agents | CrewAI 0.63 | Orchestration multi-agents |
| Embeddings | SentenceTransformers all-MiniLM-L6-v2 | Vectorisation RAG |
| Vector DB | ChromaDB 0.5 | Stockage et recherche vectorielle |
| Backend | FastAPI + Python 3.11 | API REST + logique métier |
| Frontend | Streamlit 1.36 | Interface utilisateur |
| Conteneurs | Docker + docker-compose | Déploiement reproductible |
| Logs | Python logging + JSONL | Gouvernance et audit |

## 6. Gouvernance

```
┌─────────────────────────────────────────────┐
│           Système de Gouvernance             │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │  Logging structuré                    │  │
│  │  - app.log: logs applicatifs          │  │
│  │  - Format: timestamp + level + msg   │  │
│  └──────────────────────────────────────┘  │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │  Audit Trail (audit.jsonl)            │  │
│  │  - plan_start: début génération       │  │
│  │  - plan_complete: fin génération      │  │
│  │  - plan_error: erreurs                │  │
│  │  - chat_message: messages chat        │  │
│  │  - chat_response: réponses chat       │  │
│  │  Format: JSON Lines, UTC timestamps   │  │
│  └──────────────────────────────────────┘  │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │  Session Tracking                     │  │
│  │  - UUID v4 par session               │  │
│  │  - Traçabilité bout en bout          │  │
│  └──────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```
