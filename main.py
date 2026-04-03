"""
BlogAI - Main FastAPI Application
Multi-Agent RAG-powered Blog Generation Platform + AI Tools Suite
Run: python main.py  |  API Docs: http://localhost:8000/api/docs
"""
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
import uvicorn, os
from dotenv import load_dotenv

load_dotenv()

from backend.routers import blog_router, agent_router, rag_router

app = FastAPI(
    title="BlogAI - Multi-Agent Blog Generator + AI Tools",
    description="RAG Blog Generation · AI Image Generator · AI Video Generator · AI Chat",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API Routers ───────────────────────────────────────────
app.include_router(blog_router.router,  prefix="/api/blog",   tags=["Blog Generation"])
app.include_router(agent_router.router, prefix="/api/agents", tags=["Agent Management"])
app.include_router(rag_router.router,   prefix="/api/rag",    tags=["RAG & Vector DB"])

# ── NEW: AI Tools API Routes ──────────────────────────────
from fastapi import HTTPException
from openai import OpenAI

@app.post("/api/image/generate", tags=["AI Image Generator"])
async def generate_image(body: dict):
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt  = body.get("prompt", "")
    size    = body.get("size", "1024x1024")
    quality = body.get("quality", "hd")
    n       = body.get("n", 1)
    if not prompt:
        raise HTTPException(400, "prompt required")
    resp = client.images.generate(model="dall-e-3", prompt=prompt, size=size, quality=quality, n=1)
    return {"url": resp.data[0].url, "revised_prompt": resp.data[0].revised_prompt}

@app.post("/api/chat/message", tags=["AI Chat"])
async def chat_message(body: dict):
    client  = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    model   = body.get("model", "gpt-4o")
    msgs    = body.get("messages", [])
    sys_p   = body.get("system_prompt", "You are a helpful AI assistant.")
    temp    = body.get("temperature", 0.7)
    max_tok = body.get("max_tokens", 2000)
    if not msgs:
        raise HTTPException(400, "messages required")
    # Map model names to actual OpenAI model strings
    model_map = {
        "gpt-4o": "gpt-4o",
        "gpt-4o-mini": "gpt-4o-mini",
        "gpt-4-turbo": "gpt-4-turbo",
        "claude-3-5-sonnet": "gpt-4o",   # fallback to gpt-4o if Claude not configured
        "gemini-pro": "gpt-4o",           # fallback to gpt-4o if Gemini not configured
    }
    resolved = model_map.get(model, "gpt-4o")
    resp = client.chat.completions.create(
        model=resolved,
        messages=[{"role": "system", "content": sys_p}] + msgs,
        temperature=temp,
        max_tokens=max_tok
    )
    return {"content": resp.choices[0].message.content, "model": resolved, "usage": dict(resp.usage)}

@app.post("/api/video/generate", tags=["AI Video Generator"])
async def generate_video(body: dict):
    # Video generation placeholder - integrate Sora/Runway when APIs are available
    prompt = body.get("prompt", "")
    model  = body.get("model", "sora")
    return {
        "status": "queued",
        "message": f"Video generation with {model} queued. Integration with Sora/Runway Gen-3 API coming soon.",
        "video_url": None,
        "prompt": prompt
    }

# ── Page Routes ───────────────────────────────────────────
@app.get("/",                response_class=HTMLResponse)
async def dashboard():        return FileResponse("frontend/pages/index.html")

@app.get("/generate",        response_class=HTMLResponse)
async def generate_page():    return FileResponse("frontend/pages/generate.html")

@app.get("/myblogs",         response_class=HTMLResponse)
async def myblogs_page():     return FileResponse("frontend/pages/myblogs.html")

@app.get("/agents",          response_class=HTMLResponse)
async def agents_page():      return FileResponse("frontend/pages/agents.html")

@app.get("/settings",        response_class=HTMLResponse)
async def settings_page():    return FileResponse("frontend/pages/settings.html")

@app.get("/image-generator", response_class=HTMLResponse)
async def image_page():       return FileResponse("frontend/pages/image-generator.html")

@app.get("/video-generator", response_class=HTMLResponse)
async def video_page():       return FileResponse("frontend/pages/video-generator.html")

@app.get("/chat",            response_class=HTMLResponse)
async def chat_page():        return FileResponse("frontend/pages/chat.html")

@app.get("/health")
async def health():
    return {"status": "healthy", "version": "2.0.0", "tools": ["blog", "image", "video", "chat"]}

# ── Static files ──────────────────────────────────────────
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
