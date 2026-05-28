import os
import uuid
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()  # charge backend/app/.env

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from agents.crew import create_weekly_plan
from governance.logger import audit_log, get_logger, read_audit_logs
from models.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    PlanRequest,
    PlanResponse,
)

from rag.vectorstore import get_document_count, index_documents, search_documents

logger = get_logger("main")

app = FastAPI(
    title="MuscuAuto API",
    description="Agent IA de planification gym — Planning d'entraînement + Résumé hebdomadaire",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    logger.info("MuscuAuto backend starting...")
    try:
        count = index_documents()
        logger.info(f"RAG: indexed {count} document chunks into ChromaDB")
    except Exception as e:
        logger.warning(f"RAG indexing failed at startup: {e} — will retry via /index")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="ok",
        service="MuscuAuto Backend",
        timestamp=datetime.utcnow().isoformat() + "Z",
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2"),
        chroma_documents=get_document_count(),
    )


@app.post("/plan", response_model=PlanResponse)
async def generate_plan(request: PlanRequest):
    session_id = request.session_id or str(uuid.uuid4())
    logger.info(f"Plan request received: session={session_id}, user={request.profile.name}")

    try:
        result = create_weekly_plan(request.profile, session_id)
        return PlanResponse(**result)
    except Exception as e:
        logger.error(f"Plan generation failed [{session_id}]: {e}")
        audit_log(session_id, "plan_error", {"error": str(e)})
        raise HTTPException(status_code=500, detail=f"Erreur lors de la génération du plan: {str(e)}")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    audit_log(request.session_id, "chat_message", {"preview": request.message[:80]})

    try:
        sources = search_documents(request.message, k=4)

        from langchain_ollama import OllamaLLM

        llm = OllamaLLM(
            model=os.getenv("OLLAMA_MODEL", "llama3.2"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=0.4,
            timeout=120,
        )

        history_text = "\n".join(
            f"{m.role.capitalize()}: {m.content}" for m in request.history[-4:]
        )

        if not sources:
            # Aucun document trouvé dans la base → refus poli
            prompt = f"""Tu es un assistant fitness strictement limité à une base de connaissances sur les exercices de musculation.

La question posée est : "{request.message}"

Aucun document pertinent n'a été trouvé dans ta base de connaissances pour répondre à cette question.
Réponds poliment en français que tu ne peux répondre qu'aux questions sur les exercices de musculation,
les groupes musculaires, les techniques d'entraînement et la récupération physique.
Ne réponds PAS à des questions hors de ce périmètre (cuisine, technologie, actualités, le projet MuscuAuto lui-même, etc.).
Sois bref (2-3 phrases maximum).

Réponse:"""
        else:
            context_text = "\n\n---\n\n".join(sources)
            prompt = f"""Tu es un assistant fitness spécialisé. Tu réponds UNIQUEMENT à partir des informations contenues dans la base de connaissances ci-dessous.

RÈGLES STRICTES :
- Tu ne réponds QU'aux questions sur les exercices de musculation, les groupes musculaires, les techniques d'entraînement et la récupération physique.
- Si la question ne concerne pas ces sujets, réponds : "Je ne peux répondre qu'aux questions sur les exercices et l'entraînement physique."
- Tu ne parles PAS du projet MuscuAuto, de son code, de sa stack technique, ni de son fonctionnement.
- Tu ne réponds PAS à partir de tes connaissances générales : uniquement depuis la BASE DE CONNAISSANCES fournie.
- Si la base ne contient pas de réponse suffisante, dis-le clairement plutôt qu'inventer.
- Réponds toujours en français, de manière concise et précise.

BASE DE CONNAISSANCES (exercices de musculation) :
{context_text}

{f"Historique récent :{chr(10)}{history_text}" if history_text else ""}

Question : {request.message}

Réponse (basée uniquement sur la base de connaissances) :"""

        response = llm.invoke(prompt)
        audit_log(request.session_id, "chat_response", {"length": len(response), "sources": len(sources)})

        return ChatResponse(
            response=response,
            session_id=request.session_id,
            sources_used=len(sources),
        )
    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/index")
async def reindex():
    try:
        count = index_documents()
        return {"status": "ok", "chunks_indexed": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/logs")
async def get_logs(limit: int = 50):
    return {"logs": read_audit_logs(limit=limit)}
