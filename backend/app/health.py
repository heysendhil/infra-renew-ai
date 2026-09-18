"""Health check endpoint.

Deterministic by design: no LLM, database, ChromaDB, or other
external service call. Used for basic liveness checks only.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def get_health() -> dict[str, str]:
    return {"status": "healthy"}
