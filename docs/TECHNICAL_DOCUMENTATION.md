# Documentation Technique — MuscuAuto

> **Projet :** Module 11 Capstone — Ynov B3  
> **Auteur :** Louis-Carlos Francisco  
> **Version :** 2.0.0  
> **Date :** Mai 2026

---

## Table des matières

1. [Vue d'ensemble](#1-vue-densemble)
2. [Architecture globale](#2-architecture-globale)
3. [Stack technique](#3-stack-technique)
4. [Composants détaillés](#4-composants-détaillés)
   - [Frontend — Streamlit](#41-frontend--streamlit)
   - [Backend — FastAPI](#42-backend--fastapi)
   - [Orchestration — CrewAI](#43-orchestration--crewai)
   - [LLM local — Ollama](#44-llm-local--ollama)
   - [Base vectorielle — ChromaDB](#45-base-vectorielle--chromadb)
   - [RAG — Retrieval-Augmented Generation](#46-rag--retrieval-augmented-generation)
   - [Export PDF — fpdf2](#47-export-pdf--fpdf2)
   - [Gouvernance & Audit](#48-gouvernance--audit)
5. [Flux de données](#5-flux-de-données)
6. [API Reference](#6-api-reference)
7. [Structure du projet](#7-structure-du-projet)
8. [Installation & Démarrage](#8-installation--démarrage)

---

## 1. Vue d'ensemble

**MuscuAuto** est une application web d'intelligence artificielle qui génère automatiquement des programmes d'entraînement de gym personnalisés. L'utilisateur saisit son profil (âge, poids, objectif, niveau, équipement disponible) et l'application produit en 2 à 5 minutes :

- Un **planning d'entraînement hebdomadaire** complet (7 jours, exercices détaillés)
- Un **résumé de semaine** avec bilan, objectifs mesurables et conseils de progression
- Un **export PDF** professionnel téléchargeable
- Un **chat IA** pour répondre aux questions fitness

### Principe clé : 100% local

Toutes les inférences LLM et les embeddings sont réalisés **en local** via Ollama. Aucune donnée utilisateur n'est envoyée sur internet. Cela garantit confidentialité, gratuité d'usage et fonctionnement hors-ligne.

---

## 2. Architecture globale

```
┌─────────────────────────────────────────────────────────────┐
│                     MACHINE HÔTE                            │
│                                                             │
│   ┌─────────────────────────────────────────────────────┐  │
│   │  Ollama (port 11434)                                │  │
│   │  ├─ llama3.2        → génération de texte (LLM)     │  │
│   │  └─ nomic-embed-text → embeddings vectoriels (RAG)  │  │
│   └──────────────────────────┬──────────────────────────┘  │
│                              │ HTTP API                     │
└──────────────────────────────┼──────────────────────────────┘
                               │
┌──────────────────────────────┼──────────────────────────────┐
│          APPLICATION (local ou Docker)                       │
│                              │                              │
│  ┌───────────────┐    HTTP    │    ┌────────────────────┐   │
│  │   Streamlit   ├────────────┼───►│     FastAPI        │   │
│  │   :8501       │  REST API  │    │     :8000          │   │
│  │               │            │    │                    │   │
│  │  - Profil     │            │    │  ┌──────────────┐  │   │
│  │  - Planning   │◄───────────┼────┤  │   CrewAI     │  │   │
│  │  - Résumé     │  JSON      │    │  │  (2 agents)  │  │   │
│  │  - PDF export │            │    │  └──────┬───────┘  │   │
│  │  - Chat IA    │            │    │         │          │   │
│  └───────────────┘            │    │  ┌──────▼───────┐  │   │
│                               │    │  │  ChromaDB    │  │   │
│                               │    │  │  (RAG)       │  │   │
│                               │    │  └──────────────┘  │   │
│                               │    └────────────────────┘   │
└───────────────────────────────┴─────────────────────────────┘
```

---

## 3. Stack technique

| Technologie | Version | Rôle | Pourquoi ce choix |
|---|---|---|---|
| **Python** | 3.11+ | Langage principal | Écosystème IA/ML le plus riche, syntaxe claire |
| **Streamlit** | 1.36 | Interface utilisateur web | Création d'UI data-app sans JavaScript, rechargement automatique |
| **FastAPI** | latest | API REST backend | Asynchrone, validation Pydantic auto, docs Swagger intégrées |
| **CrewAI** | latest | Orchestration multi-agents | Abstraction simple pour créer des agents IA collaboratifs |
| **Ollama** | latest | Serveur LLM local | Exécuter des LLMs en local sans API payante ni envoi de données |
| **llama3.2** | 3B | Modèle de langage | Bon équilibre performance/vitesse sur CPU/GPU grand public |
| **ChromaDB** | 0.4+ | Base de données vectorielle | Stockage et recherche d'embeddings, simple à intégrer en Python |
| **nomic-embed-text** | v1 | Modèle d'embeddings | Embeddings de haute qualité, disponible via Ollama en local |
| **LangChain** | 0.3+ | Intégration LLM/outils | Connecteurs pour Ollama et outils compatibles CrewAI |
| **fpdf2** | 2.7.9 | Génération PDF | Bibliothèque Python pure, légère, sans dépendances système |
| **Pydantic** | 2+ | Validation des données | Schémas de données typés, validation automatique des requêtes API |
| **Docker Compose** | 3.9 | Déploiement conteneurisé | Reproductibilité, isolation des services, démarrage en 1 commande |

---

## 4. Composants détaillés

### 4.1 Frontend — Streamlit

**Fichier :** `frontend/app.py`

#### À quoi ça sert ?
Streamlit est le point d'entrée utilisateur. Il fournit une interface web interactive sans nécessiter de développement frontend classique (HTML/CSS/JS). Chaque interaction utilisateur déclenche une re-exécution du script Python.

#### Ce qu'il fait dans MuscuAuto
- **Sidebar** : Formulaire de saisie du profil utilisateur (prénom, âge, poids, taille, objectif, niveau, équipement)
- **Onglet Générer** : Bouton de lancement de la génération du planning, appel POST `/plan`
- **Onglet Planning Gym** : Affichage du planning par jour sous forme de cartes expandables (accordéon), avec métriques rapides (nb séances, repos)
- **Onglet Résumé Semaine** : Affichage du résumé hebdomadaire + bouton génération PDF
- **Onglet Chat IA** : Interface de chat avec historique, appel POST `/chat`
- **Onglet Audit** : Tableau des logs d'actions + bouton réindexation RAG

#### Fonctions clés
```python
render_sidebar()       # Collecte le profil utilisateur, retourne un dict
api_generate_plan()    # POST /plan → déclenche la génération CrewAI
render_workout_tab()   # Parse le texte par jour et affiche les cartes
generate_pdf()         # Construit le PDF avec fpdf2 en mémoire
strip_agent_reasoning() # Nettoie les traces de raisonnement agent
```

---

### 4.2 Backend — FastAPI

**Fichier :** `backend/app/main.py`

#### À quoi ça sert ?
FastAPI expose les fonctionnalités IA via une API REST HTTP. Il fait le lien entre l'interface utilisateur et la logique métier (agents, RAG, LLM).

#### Endpoints

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/health` | Statut du service, modèle Ollama, nb de documents RAG |
| `POST` | `/plan` | Génère le planning complet via CrewAI |
| `POST` | `/chat` | Chat IA avec contexte RAG |
| `POST` | `/index` | Réindexe les documents dans ChromaDB |
| `GET` | `/logs` | Retourne les derniers logs d'audit |

#### Validation automatique avec Pydantic
FastAPI utilise les schémas Pydantic définis dans `models/schemas.py` pour valider automatiquement les corps de requêtes et les réponses. Si un champ est manquant ou du mauvais type, une erreur 422 est retournée automatiquement.

#### Startup
Au démarrage du serveur, `index_documents()` est appelé automatiquement pour charger et vectoriser les fichiers Markdown de `data/` dans ChromaDB.

---

### 4.3 Orchestration — CrewAI

**Fichier :** `backend/app/agents/crew.py`

#### À quoi ça sert ?
CrewAI est un framework d'orchestration d'agents IA. Il permet de définir des agents avec des rôles, des objectifs et des outils, puis de les faire collaborer sur des tâches en séquence ou en parallèle.

#### Pourquoi CrewAI plutôt qu'un simple prompt ?
Un seul prompt LLM ne peut pas efficacement accomplir plusieurs tâches complexes et interdépendantes. CrewAI décompose le problème en agents spécialisés, chacun expert dans son domaine, qui se passent le contexte de leurs résultats.

#### Les 2 agents de MuscuAuto

**Agent 1 — Coach Sportif Expert**
```
Rôle    : Créer le programme d'entraînement hebdomadaire
Outils  : knowledge_search (RAG ChromaDB)
Tâche   : Génère 7 jours d'entraînement avec exercices détaillés
           (groupes musculaires, séries, reps, temps de repos, conseils)
```

**Agent 2 — Coordinateur de Planning Sportif**
```
Rôle    : Synthétiser et résumer la semaine
Outils  : knowledge_search (RAG ChromaDB)
Contexte: Reçoit le résultat de l'Agent 1
Tâche   : Produit le résumé de semaine (tableau, bilan, objectifs,
           progression semaine suivante)
```

#### Processus séquentiel
```
Agent 1 (Coach) ──► workout_task.output
                                        ──► Agent 2 (Coordinateur) ──► summary_task.output
```

#### Nettoyage de l'output
Les LLMs incluent parfois leur raisonnement interne (`Thought:`, `Action:`, `Observation:`) dans leur réponse. La fonction `_strip_agent_reasoning()` extrait uniquement la réponse finale (`Final Answer:`) ou supprime les lignes de raisonnement si absent.

---

### 4.4 LLM local — Ollama

**URL :** `http://localhost:11434`

#### À quoi ça sert ?
Ollama est un outil qui permet d'exécuter des modèles de langage (LLMs) en local sur sa machine, via une API HTTP compatible OpenAI. Il gère le téléchargement, le stockage et l'inférence des modèles.

#### Pourquoi Ollama ?
- **Gratuit** : aucun coût par token contrairement à OpenAI/Anthropic
- **Privé** : les données ne quittent jamais la machine
- **Simple** : une commande pour télécharger et lancer un modèle
- **Compatible** : API HTTP standard utilisable avec LangChain et LiteLLM

#### Modèles utilisés

| Modèle | Rôle | Endpoint |
|---|---|---|
| `llama3.2` (3B) | Génération de texte — agents CrewAI et chat | `/v1/chat/completions` |
| `nomic-embed-text` | Embeddings vectoriels pour le RAG | `/api/embeddings` |

#### Configuration dans MuscuAuto
```python
# crew.py — LLM pour les agents CrewAI
LLM(
    model="openai/llama3.2",          # prefix "openai/" = format OpenAI-compatible
    base_url="http://localhost:11434/v1",  # endpoint OpenAI d'Ollama
    api_key="ollama",
    temperature=0.6,
)

# vectorstore.py — Embeddings pour le RAG
POST http://localhost:11434/api/embeddings
{ "model": "nomic-embed-text", "prompt": "<texte>" }
```

---

### 4.5 Base vectorielle — ChromaDB

**Fichier :** `backend/app/rag/vectorstore.py`

#### À quoi ça sert ?
ChromaDB est une base de données spécialisée dans le stockage et la recherche de vecteurs d'embeddings. Elle permet de retrouver des documents sémantiquement proches d'une requête, même si les mots exacts diffèrent.

#### Modes de fonctionnement

| Mode | Config | Usage |
|---|---|---|
| **Local** | `CHROMA_MODE=local` | Développement — stockage fichier local (`./chroma_data`) |
| **HTTP** | `CHROMA_MODE=http` | Production Docker — service ChromaDB dédié (`chromadb:8000`) |

#### Collection principale
```
Nom         : muscuauto_kb
Métrique    : cosine similarity
Documents   : exercises.md + (autres fichiers .md dans data/)
Chunks      : ~400 caractères avec overlap de 20 mots
Total       : ~89 chunks indexés
```

#### Cycle de vie des données
```
1. INDEXATION (startup)
   data/*.md → chunking → embedding (nomic-embed-text) → upsert ChromaDB

2. REQUÊTE (runtime)
   query → embedding → cosine search (top-4) → chunks retournés → contexte LLM
```

---

### 4.6 RAG — Retrieval-Augmented Generation

#### Qu'est-ce que le RAG ?
Le RAG est une technique qui enrichit les prompts LLM avec des documents pertinents issus d'une base de connaissances locale. Au lieu de demander au LLM de tout inventer, on lui fournit des extraits fiables sur lesquels baser sa réponse.

#### Pourquoi le RAG dans MuscuAuto ?
Sans RAG, le LLM génère des exercices de mémoire avec risque d'hallucinations (exercices incorrects, séries irréalistes). Avec le RAG, il s'appuie sur la base `exercises.md` qui contient des données vérifiées.

#### Flux RAG dans MuscuAuto
```
Agent demande : "exercices pectoraux débutant"
       │
       ▼
knowledge_search(query)          ← outil CrewAI (@tool decorator)
       │
       ▼
get_embedding(query)             ← nomic-embed-text via Ollama
       │
       ▼
ChromaDB.query(embedding, k=4)   ← top 4 chunks les plus proches
       │
       ▼
"[Extrait 1] Développé couché..."  ← contexte injecté dans le prompt
"[Extrait 2] Pompes..."
"[Extrait 3] Écarté haltères..."
"[Extrait 4] Développé incliné..."
       │
       ▼
LLM génère le programme en s'appuyant sur ces données
```

#### Base de connaissances (`data/fitness/`)
```
exercises.md     → ~220 lignes — exercices par groupe musculaire
                   (pectoraux, dos, épaules, bras, jambes, abdos)
                   avec séries, reps, variantes, conseils techniques
```

---

### 4.7 Export PDF — fpdf2

**Fichier :** `frontend/app.py` — fonctions `generate_pdf()`, `_pdf_*`

#### À quoi ça sert ?
fpdf2 est une bibliothèque Python pure qui génère des fichiers PDF sans dépendances système (pas de LaTeX, pas de Chromium, pas de Java). Le PDF est construit en mémoire et retourné comme bytes téléchargeables via Streamlit.

#### Pourquoi fpdf2 ?
- **Léger** : pas de dépendance système lourde
- **Simple** : API Python directe (set_font, cell, multi_cell)
- **Portable** : fonctionne partout où Python tourne
- **En mémoire** : `pdf.output()` retourne des bytes, pas besoin d'écrire sur disque

#### Structure du PDF généré
```
Page 1 — Page de garde
  ├─ Bandeau rouge "MUSCUAUTO"
  ├─ Sous-titre "Planning Gym Personnalisé - Agent IA"
  ├─ Date de génération
  └─ Tableau du profil utilisateur (nom, âge, objectif, niveau...)

Pages 2-N — Programme d'entraînement
  └─ Une section colorée par jour
     ├─ En-tête rouge (jour + type : Entraînement / Repos)
     └─ Contenu détaillé des exercices

Dernières pages — Résumé de la semaine
  ├─ Tableau récapitulatif
  ├─ Bilan global
  ├─ Objectifs mesurables
  └─ Conseils de progression
```

#### Gestion des caractères
fpdf2 avec les polices Helvetica (Latin-1) ne supporte pas l'Unicode. Tous les textes passent par `_clean_text()` qui :
1. Remplace les accents (`é→e`, `à→a`, `ç→c`...)
2. Remplace les caractères spéciaux (`—→-`, `•→-`, `×→x`...)
3. Encode en Latin-1 avec `errors="ignore"` comme filet de sécurité

---

### 4.8 Gouvernance & Audit

**Fichier :** `backend/app/governance/logger.py`

#### À quoi ça sert ?
Le module de gouvernance assure la traçabilité complète de toutes les actions du système. Chaque génération, chaque message chat, chaque erreur est enregistrée avec un timestamp et un ID de session.

#### Deux niveaux de logs

**1. Logs applicatifs** (`logs/app.log`)
```
Format : timestamp - module - level - message
Exemple: 2026-05-27 12:30:08 - main - INFO - Plan request received: session=abc...
Usage  : Debug, monitoring, erreurs
```

**2. Audit trail** (`logs/audit.jsonl`)
```json
{ "timestamp": "2026-05-27T12:30:08Z", "session_id": "abc123", "action": "plan_start", "details": {"name": "Alex", "goal": "perte_de_poids"} }
{ "timestamp": "2026-05-27T12:33:12Z", "session_id": "abc123", "action": "plan_complete", "details": {"result_length": 4521, "agents_used": 2} }
```

#### Actions auditées

| Action | Déclencheur |
|---|---|
| `plan_start` | Début de génération d'un planning |
| `plan_complete` | Fin de génération avec succès |
| `plan_error` | Erreur pendant la génération |
| `chat_message` | Message envoyé par l'utilisateur |
| `chat_response` | Réponse générée par le LLM |

#### Session tracking
Chaque session utilisateur reçoit un **UUID v4** unique généré côté frontend au démarrage. Cet UUID est transmis à chaque appel API, permettant de tracer tout le parcours d'un utilisateur.

---

## 5. Flux de données

### Génération d'un planning (appel `/plan`)

```
Utilisateur
    │  Remplit le formulaire profil (sidebar Streamlit)
    │  Clique "Générer mon planning"
    ▼
Streamlit (frontend)
    │  POST /plan
    │  { profile: {...}, session_id: "uuid" }
    ▼
FastAPI (backend)
    │  Valide la requête via Pydantic (UserProfile)
    │  Appelle create_weekly_plan(profile, session_id)
    ▼
CrewAI — Agent 1 (Coach Sportif)
    │  Reçoit le profil utilisateur dans le prompt
    │  Appelle knowledge_search("exercices pectoraux débutant")
    │      → ChromaDB: embedding de la requête via nomic-embed-text
    │      → top-4 chunks de exercises.md retournés
    │  Génère le programme 7 jours via llama3.2 (Ollama)
    │  Output: texte structuré Lundi→Dimanche
    ▼
CrewAI — Agent 2 (Coordinateur)
    │  Reçoit le planning de l'Agent 1 comme contexte
    │  Génère le résumé de semaine via llama3.2 (Ollama)
    │  Output: tableau + bilan + objectifs + progression
    ▼
FastAPI
    │  Nettoie les outputs (supprime le raisonnement interne)
    │  Écrit dans audit.jsonl (plan_complete)
    │  Retourne { workout_plan, weekly_summary, session_id, generated_at }
    ▼
Streamlit
    │  Affiche le planning (cartes par jour)
    │  Affiche le résumé de semaine
    │  Propose l'export PDF
    ▼
Utilisateur
```

### Export PDF

```
Clic "Générer le PDF"
    │
    ▼
generate_pdf(profile, workout_text, summary_text)
    │  Crée un objet FPDF en mémoire
    │  Page de garde → profil → planning (par jour) → résumé
    │  _clean_text() sur chaque chaîne (Latin-1 encoding)
    │  pdf.output() → bytes
    ▼
st.download_button(data=pdf_bytes, file_name="planning_alex_20260527.pdf")
    │
    ▼
Téléchargement navigateur
```

---

## 6. API Reference

### `GET /health`
Vérifie que le backend est opérationnel.

**Réponse :**
```json
{
  "status": "ok",
  "service": "MuscuAuto Backend",
  "timestamp": "2026-05-27T12:30:00Z",
  "ollama_model": "llama3.2",
  "chroma_documents": 89
}
```

---

### `POST /plan`
Génère un planning de gym complet.

**Corps de la requête :**
```json
{
  "session_id": "uuid-optionnel",
  "profile": {
    "name": "Alex",
    "age": 25,
    "weight_kg": 75.0,
    "height_cm": 175.0,
    "fitness_goal": "perte_de_poids",
    "fitness_level": "debutant",
    "gym_days_per_week": 4,
    "available_equipment": ["haltères", "barres olympiques"]
  }
}
```

**Valeurs possibles :**
- `fitness_goal` : `perte_de_poids` | `prise_de_masse` | `endurance` | `maintien`
- `fitness_level` : `debutant` | `intermediaire` | `avance`
- `gym_days_per_week` : entier entre 2 et 6

**Réponse :**
```json
{
  "session_id": "66c97aec-...",
  "workout_plan": "**Lundi — Pectoraux & Triceps**\n...",
  "weekly_summary": "**Récapitulatif Semaine**\n...",
  "generated_at": "2026-05-27T12:33:12Z"
}
```

---

### `POST /chat`
Pose une question à l'agent IA avec contexte RAG.

**Corps de la requête :**
```json
{
  "message": "Quels exercices pour les épaules ?",
  "session_id": "uuid",
  "history": [
    { "role": "user", "content": "..." },
    { "role": "assistant", "content": "..." }
  ]
}
```

**Réponse :**
```json
{
  "response": "Pour les épaules, je recommande...",
  "session_id": "uuid",
  "sources_used": 3
}
```

---

### `POST /index`
Réindexe les documents Markdown dans ChromaDB.

**Réponse :**
```json
{ "status": "ok", "chunks_indexed": 89 }
```

---

### `GET /logs?limit=30`
Retourne les derniers logs d'audit.

**Réponse :**
```json
{
  "logs": [
    {
      "timestamp": "2026-05-27T12:30:08Z",
      "session_id": "abc123",
      "action": "plan_start",
      "details": { "name": "Alex", "goal": "perte_de_poids" }
    }
  ]
}
```

---

## 7. Structure du projet

```
MuscuAuto/
│
├── frontend/
│   ├── app.py                  # Application Streamlit (UI complète)
│   ├── requirements.txt        # streamlit, requests, pandas, fpdf2
│   └── Dockerfile              # Image Docker frontend
│
├── backend/
│   ├── requirements.txt        # fastapi, uvicorn, crewai, chromadb...
│   ├── Dockerfile              # Image Docker backend
│   └── app/
│       ├── main.py             # Entrée FastAPI — routes HTTP
│       ├── .env                # Variables d'environnement (local)
│       │
│       ├── agents/
│       │   └── crew.py         # Agents CrewAI + logique de génération
│       │
│       ├── models/
│       │   └── schemas.py      # Schémas Pydantic (UserProfile, PlanResponse...)
│       │
│       ├── tools/
│       │   └── rag_tool.py     # Outil knowledge_search (@tool CrewAI)
│       │
│       ├── rag/
│       │   └── vectorstore.py  # ChromaDB — indexation + recherche
│       │
│       ├── governance/
│       │   └── logger.py       # Logging + audit trail JSONL
│       │
│       ├── chroma_data/        # Base ChromaDB persistée (local)
│       └── logs/
│           └── app.log         # Logs applicatifs
│
├── data/
│   └── fitness/
│       └── exercises.md        # Base de connaissances — exercices
│
├── docs/
│   ├── architecture.md         # Diagrammes d'architecture
│   └── TECHNICAL_DOCUMENTATION.md  # Ce document
│
├── logs/
│   ├── app.log                 # Logs globaux
│   └── audit.jsonl             # Audit trail JSON Lines
│
├── docker-compose.yml          # Orchestration Docker (3 services)
├── Makefile                    # Commandes make run/stop/build/logs
├── .env.example                # Template variables d'environnement
└── README.md                   # Documentation utilisateur
```

---

## 8. Installation & Démarrage

### Prérequis

| Outil | Version min | Rôle |
|---|---|---|
| Python | 3.11+ | Runtime backend + frontend |
| Ollama | latest | LLM + embeddings en local |
| Docker Desktop | 4+ | Déploiement conteneurisé (optionnel) |

### Variables d'environnement (`backend/app/.env`)

```env
OLLAMA_BASE_URL=http://localhost:11434   # URL du serveur Ollama
OLLAMA_MODEL=llama3.2                   # Modèle LLM à utiliser
EMBED_MODEL=nomic-embed-text            # Modèle d'embeddings
CHROMA_MODE=local                       # "local" ou "http" (Docker)
CHROMA_LOCAL_PATH=./chroma_data         # Chemin stockage ChromaDB local
DATA_DIR=../../data                     # Chemin vers les fichiers .md
OPENAI_API_KEY=NA                       # Requis par LiteLLM (valeur fictive)
```

### Lancement local (sans Docker)

```bash
# 1. Télécharger les modèles Ollama
ollama pull llama3.2
ollama pull nomic-embed-text

# 2. Backend
cd backend
pip install -r requirements.txt
cd app
copy .env.local .env          # Windows
python -m uvicorn main:app --reload --port 8000

# 3. Frontend (nouveau terminal)
cd frontend
pip install -r requirements.txt
python -m streamlit run app.py
```

**Accès :** http://localhost:8501

### Lancement Docker

```bash
docker compose up -d --build
```

**Services :**
- Frontend : http://localhost:8501
- Backend API : http://localhost:8000
- Docs API (Swagger) : http://localhost:8000/docs
- ChromaDB : http://localhost:8001

---

*Documentation générée pour le projet MuscuAuto — Ynov B3 Capstone Module 11*
