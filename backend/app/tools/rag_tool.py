from __future__ import annotations

from typing import Union

from crewai.tools import tool

from rag.vectorstore import search_documents


def _coerce_query(query: Union[str, dict]) -> str:
    """Normalise l'entrée : llama3.2 envoie parfois un dict au lieu d'une str."""
    if isinstance(query, dict):
        return (
            query.get("description")
            or query.get("query")
            or query.get("value")
            or next(iter(query.values()), "")
        )
    return str(query).strip()


@tool("knowledge_search")
def knowledge_search(query: Union[str, dict]) -> str:
    """Recherche dans la base de connaissances locale: exercices de musculation,
    programmes d'entraînement, guides fitness.
    Paramètre query: chaîne de caractères (ex: "exercices pectoraux débutant")."""
    q = _coerce_query(query)
    if not q:
        return "Aucun résultat trouvé dans la base de connaissances."
    results = search_documents(q, k=4)
    if not results:
        return "Aucun résultat trouvé dans la base de connaissances."
    return "\n\n---\n\n".join(f"[Extrait {i+1}]\n{doc}" for i, doc in enumerate(results))
