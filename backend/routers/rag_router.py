"""
backend/routers/rag_router.py
RAG & Vector DB endpoints — /api/rag/...
"""

from fastapi import APIRouter, HTTPException
from backend.models import URLIngestRequest
from backend.rag import RAGEngine

router = APIRouter()
rag    = RAGEngine()


@router.post("/ingest")
async def ingest(req: URLIngestRequest):
    res = rag.ingest_urls(req.urls, req.agent_name, req.agent_name)
    return {"message": "Ingestion complete", **res}


@router.post("/search")
async def search(body: dict):
    query = body.get("query", "")
    col   = body.get("collection", "general")
    topk  = body.get("top_k", 5)
    if not query:
        raise HTTPException(400, "query required")
    return {"query": query,
            "results": rag.db.search(col, query, topk)}


@router.get("/collections")
async def collections():
    return {"collections": rag.db.list_collections()}


@router.delete("/collections/{name}")
async def delete_col(name: str):
    rag.db.delete_collection(name)
    return {"message": f"Collection '{name}' deleted"}
