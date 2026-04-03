"""
backend/routers/blog_router.py
Blog generation endpoints — /api/blog/...
"""

import uuid, re
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks
from backend.models import BlogGenerateRequest, BlogPost
from backend.agents import AgentOrchestrator

router = APIRouter()

# In-memory stores (use Redis/DB in production)
jobs:  dict = {}
blogs: dict = {}


# ── POST /generate ─────────────────────────────────────────
@router.post("/generate")
async def generate_blog(req: BlogGenerateRequest,
                        background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "status": "pending", "progress": 0,
        "message": "Job queued…", "result": None
    }
    background_tasks.add_task(_run, job_id, req)
    return {"job_id": job_id, "status": "pending"}


async def _run(job_id: str, req: BlogGenerateRequest):
    def progress(pct: int, msg: str):
        jobs[job_id].update(status="running", progress=pct, message=msg)

    try:
        orch = AgentOrchestrator(
            model=req.ai_model.value,
            collection="general"
        )
        chain = [a.value for a in req.agent_chain] if req.agent_chain else None
        ctx   = orch.run(
            topic=req.topic, keywords=req.keywords,
            tone=req.tone.value, target_length=req.target_length,
            language=req.language, url_sources=req.url_sources,
            agent_chain=chain, on_progress=progress
        )

        content   = ctx.get("blog_content", "")
        seo       = ctx.get("seo_data", {})
        wc        = len(content.split())
        title_m   = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        title     = title_m.group(1) if title_m else seo.get("seo_title", req.topic)

        post = BlogPost(
            id=str(uuid.uuid4()), title=title, content=content,
            topic=req.topic, keywords=req.keywords or [],
            ai_model=req.ai_model.value, tone=req.tone.value,
            word_count=wc, language=req.language,
            sources=ctx.get("sources", []),
            created_at=datetime.utcnow(),
            metadata={"seo_data": seo, "agent_log": ctx.get("agent_log", [])}
        )
        blogs[post.id] = post
        jobs[job_id].update(status="completed", progress=100,
                            message="Done!", result=post.model_dump())
    except Exception as e:
        jobs[job_id].update(status="failed", message=str(e))


# ── GET /status/{job_id} ───────────────────────────────────
@router.get("/status/{job_id}")
async def status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    return jobs[job_id]


# ── GET /list ──────────────────────────────────────────────
@router.get("/list")
async def list_blogs():
    return [b.model_dump() for b in blogs.values()]


# ── GET /{blog_id} ─────────────────────────────────────────
@router.get("/{blog_id}")
async def get_blog(blog_id: str):
    if blog_id not in blogs:
        raise HTTPException(404, "Blog not found")
    return blogs[blog_id]


# ── DELETE /{blog_id} ──────────────────────────────────────
@router.delete("/{blog_id}")
async def delete_blog(blog_id: str):
    if blog_id not in blogs:
        raise HTTPException(404, "Blog not found")
    del blogs[blog_id]
    return {"message": "Deleted"}


# ── PUT /{blog_id} ─────────────────────────────────────────
@router.put("/{blog_id}")
async def update_blog(blog_id: str, body: dict):
    if blog_id not in blogs:
        raise HTTPException(404, "Blog not found")
    b = blogs[blog_id]
    if "content" in body:
        b.content    = body["content"]
        b.word_count = len(b.content.split())
    if "title" in body:
        b.title = body["title"]
    blogs[blog_id] = b
    return b
