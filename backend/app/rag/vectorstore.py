import os
import time
from pathlib import Path

import chromadb
import httpx

from governance.logger import get_logger

logger = get_logger(__name__)

CHROMA_HOST = os.getenv("CHROMA_HOST", "chromadb")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
CHROMA_MODE = os.getenv("CHROMA_MODE", "http")  # "http" (Docker) or "local"
CHROMA_LOCAL_PATH = os.getenv("CHROMA_LOCAL_PATH", "./chroma_data")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
COLLECTION_NAME = "muscuauto_kb"


def get_embedding(text: str) -> list[float]:
    response = httpx.post(
        f"{OLLAMA_BASE_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text},
        timeout=60.0,
    )
    response.raise_for_status()
    return response.json()["embedding"]


def get_chroma_client():
    if CHROMA_MODE == "local":
        return chromadb.PersistentClient(path=CHROMA_LOCAL_PATH)
    for attempt in range(5):
        try:
            client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
            client.heartbeat()
            return client
        except Exception as e:
            if attempt < 4:
                logger.warning(f"ChromaDB not ready ({attempt + 1}/5): {e}. Retry in 3s…")
                time.sleep(3)
            else:
                raise


def get_collection() -> chromadb.Collection:
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def _chunk_text(text: str, chunk_size: int = 400, overlap_words: int = 20) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 40]
    chunks = []
    for para in paragraphs:
        if len(para) <= chunk_size:
            chunks.append(para)
        else:
            words = para.split()
            current: list[str] = []
            for word in words:
                current.append(word)
                if len(" ".join(current)) >= chunk_size:
                    chunks.append(" ".join(current))
                    current = current[-overlap_words:]
            if current:
                chunks.append(" ".join(current))
    return chunks


def index_documents() -> int:
    collection = get_collection()
    total = 0

    for md_file in DATA_DIR.rglob("*.md"):
        content = md_file.read_text(encoding="utf-8")
        chunks = _chunk_text(content)

        for i, chunk in enumerate(chunks):
            doc_id = f"{md_file.stem}_{i}"
            try:
                embedding = get_embedding(chunk)
                collection.upsert(
                    ids=[doc_id],
                    embeddings=[embedding],
                    documents=[chunk],
                    metadatas=[{"source": md_file.name, "category": md_file.parent.name}],
                )
                total += 1
            except Exception as e:
                logger.warning(f"Failed to index chunk {doc_id}: {e}")

    logger.info(f"Indexed {total} chunks (model: {EMBED_MODEL})")
    return total


def search_documents(query: str, k: int = 5) -> list[str]:
    try:
        collection = get_collection()
        count = collection.count()
        if count == 0:
            return []

        embedding = get_embedding(query)
        results = collection.query(
            query_embeddings=[embedding],
            n_results=min(k, count),
        )
        if results and results.get("documents"):
            return results["documents"][0]
    except Exception as e:
        logger.error(f"Search failed: {e}")
    return []


def get_document_count() -> int:
    try:
        return get_collection().count()
    except Exception:
        return 0
