# BlogAI — Multi-Agent RAG Blog Generator

A full-stack AI-powered blog generation platform using FastAPI, OpenAI GPT-4o, ChromaDB (vector database), and a 6-agent pipeline.

---

## 📁 Project Structure

```
blogai/
├── main.py                        ← FastAPI app entry point (run this)
├── requirements.txt               ← Python dependencies
├── .env.example                   ← Copy to .env and add your API key
│
├── backend/
│   ├── __init__.py
│   ├── models/
│   │   └── __init__.py            ← Pydantic request/response models
│   ├── rag/
│   │   └── __init__.py            ← RAG Engine + ChromaDB + Web Scraper
│   ├── agents/
│   │   └── __init__.py            ← 6 AI Agents + Orchestrator pipeline
│   └── routers/
│       ├── __init__.py
│       ├── blog_router.py         ← /api/blog/ endpoints
│       ├── agent_router.py        ← /api/agents/ endpoints
│       └── rag_router.py          ← /api/rag/ endpoints
│
├── frontend/
│   ├── css/
│   │   └── style.css              ← Full dark theme UI (matches screenshots)
│   ├── js/
│   │   └── utils.js               ← Shared API helpers + utilities
│   └── pages/
│       ├── index.html             ← Dashboard
│       ├── generate.html          ← Blog Generator (main screen)
│       ├── myblogs.html           ← Blog Library
│       ├── agents.html            ← Agent Manager
│       └── settings.html          ← Configuration
│
└── data/
    └── chroma_db/                 ← ChromaDB vector storage (auto-created)
```

---

## 🚀 Quick Start

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
```
Edit `.env` and set your OpenAI API key:
```
OPENAI_API_KEY=sk-your-key-here
```

### 3. Run the server
```bash
python main.py
```

### 4. Open in browser
- **App:** http://localhost:8000
- **API Docs:** http://localhost:8000/api/docs

---

## 🤖 The 6 AI Agents

| Agent | Role | What it does |
|---|---|---|
| **URL Scraper** | Web context | Scrapes provided URLs, extracts clean text |
| **Research** | Fact gathering | Queries ChromaDB via RAG semantic search |
| **SEO** | Optimization | Generates title, meta, keywords, headings |
| **Writer** | Content creation | Writes full blog using research + SEO data |
| **Editor** | Polish | Fixes grammar, flow, consistency |
| **Fact Checker** | Accuracy | Verifies claims, adds hedging language |

---

## 🧠 RAG + Vector DB Flow

```
URLs → Web Scraper → Text Chunks (1000w, 200 overlap)
     → OpenAI Embeddings (text-embedding-3-small)
     → ChromaDB (cosine similarity, persistent)
     
At generation time:
Query → Embed → Top-K search → Context injected into Writer Agent
```

---

## 🔌 API Endpoints

### Blog
| Method | Endpoint | Description |
|---|---|---|
| POST | /api/blog/generate | Start blog generation job |
| GET  | /api/blog/status/{job_id} | Poll generation progress |
| GET  | /api/blog/list | List all blogs |
| GET  | /api/blog/{id} | Get single blog |
| PUT  | /api/blog/{id} | Update blog |
| DELETE | /api/blog/{id} | Delete blog |

### Agents
| Method | Endpoint | Description |
|---|---|---|
| POST | /api/agents/create | Create agent + ingest URLs |
| GET  | /api/agents/list | List all agents |
| POST | /api/agents/{id}/add-urls | Add URLs to agent |
| GET  | /api/agents/{id}/test | Test RAG retrieval |
| DELETE | /api/agents/{id} | Delete agent |

### RAG / Vector DB
| Method | Endpoint | Description |
|---|---|---|
| POST | /api/rag/ingest | Ingest URLs into vector DB |
| POST | /api/rag/search | Semantic search |
| GET  | /api/rag/collections | List ChromaDB collections |
| DELETE | /api/rag/collections/{name} | Delete collection |

---

## 🖥️ Frontend Pages

| Page | Path | Description |
|---|---|---|
| Dashboard | `/` | Stats, recent blogs, pipeline overview |
| Generate | `/generate` | Model picker, topic, agents, live progress |
| My Blogs | `/myblogs` | Blog library with search, filter, view, delete |
| Agents | `/agents` | Create/manage agents with URL knowledge bases |
| Settings | `/settings` | API keys, model defaults, ChromaDB viewer |
