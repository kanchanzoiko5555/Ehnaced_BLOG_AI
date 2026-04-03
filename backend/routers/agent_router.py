"""
backend/routers/agent_router.py
Agent CRUD + URL ingestion — /api/agents/...
"""

import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException
from backend.models import AgentCreateRequest
from backend.rag import RAGEngine

router = APIRouter()
rag    = RAGEngine()
store: dict = {}   # agent_id → agent dict


# ── POST /create ───────────────────────────────────────────
@router.post("/create")
async def create_agent(req: AgentCreateRequest):
    aid        = str(uuid.uuid4())
    col_name   = f"agent_{aid[:8]}"
    chunks     = 0

    if req.url_sources:
        res    = rag.ingest_urls(req.url_sources, col_name, req.name)
        chunks = res.get("chunks_added", 0)

    agent = {
        "id": aid, "name": req.name,
        "agent_type": req.agent_type.value,
        "description": req.description,
        "url_sources": req.url_sources,
        "collection_name": col_name,
        "documents_count": chunks,
        "system_prompt": req.system_prompt,
        "created_at": datetime.utcnow().isoformat(),
        "status": "active"
    }
    store[aid] = agent
    return agent


# ── GET /list ──────────────────────────────────────────────
@router.get("/list")
async def list_agents():
    return list(store.values())


# ── GET /{agent_id} ────────────────────────────────────────
@router.get("/{agent_id}")
async def get_agent(agent_id: str):
    if agent_id not in store:
        raise HTTPException(404, "Agent not found")
    return store[agent_id]


# ── DELETE /{agent_id} ─────────────────────────────────────
@router.delete("/{agent_id}")
async def delete_agent(agent_id: str):
    if agent_id not in store:
        raise HTTPException(404, "Agent not found")
    rag.db.delete_collection(store[agent_id]["collection_name"])
    del store[agent_id]
    return {"message": "Agent deleted"}


# ── POST /{agent_id}/add-urls ──────────────────────────────
@router.post("/{agent_id}/add-urls")
async def add_urls(agent_id: str, body: dict):
    if agent_id not in store:
        raise HTTPException(404, "Agent not found")
    urls = body.get("urls", [])
    if not urls:
        raise HTTPException(400, "No URLs provided")
    a   = store[agent_id]
    res = rag.ingest_urls(urls, a["collection_name"], a["name"])
    a["url_sources"].extend(urls)
    a["documents_count"] += res.get("chunks_added", 0)
    store[agent_id] = a
    return {"message": "URLs added", "chunks_added": res.get("chunks_added", 0)}


# ── GET /{agent_id}/test ───────────────────────────────────
@router.get("/{agent_id}/test")
async def test_agent(agent_id: str, query: str = "What is this about?"):
    if agent_id not in store:
        raise HTTPException(404, "Agent not found")
    a   = store[agent_id]
    ctx = rag.retrieve(query, a["collection_name"], top_k=3)
    return {
        "agent": a["name"],
        "query": query,
        "retrieved_context": ctx[:2000] if ctx else "No context found"
    }
