"""
backend/rag/__init__.py
RAG Engine = Web Scraper + ChromaDB Vector Database + Retrieval
"""

import os
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime

import chromadb
from chromadb.config import Settings
from openai import OpenAI
import requests
from bs4 import BeautifulSoup


# ══════════════════════════════════════════════════════════
#  VECTOR DATABASE  (ChromaDB)
# ══════════════════════════════════════════════════════════
class VectorDatabase:
    """Persistent ChromaDB vector store with OpenAI embeddings."""

    EMBED_MODEL = "text-embedding-3-small"

    def __init__(self, persist_dir: str = "./data/chroma_db"):
        os.makedirs(persist_dir, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False)
        )
        self.openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    # ── helpers ───────────────────────────────────────────
    def _embed(self, text: str) -> List[float]:
        resp = self.openai.embeddings.create(
            model=self.EMBED_MODEL,
            input=text[:8000]
        )
        return resp.data[0].embedding

    def _safe_name(self, name: str) -> str:
        return name.lower().replace(" ", "_").replace("-", "_")[:60]

    def _chunk(self, text: str, size: int = 1000, overlap: int = 200) -> List[str]:
        words = text.split()
        chunks, step = [], size - overlap
        for i in range(0, len(words), step):
            chunk = " ".join(words[i: i + size])
            if chunk.strip():
                chunks.append(chunk)
        return chunks

    # ── public API ────────────────────────────────────────
    def get_collection(self, name: str):
        return self.client.get_or_create_collection(
            name=self._safe_name(name),
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, collection_name: str,
                      texts: List[str], metadatas: List[Dict],
                      ids: Optional[List[str]] = None) -> int:
        col = self.get_collection(collection_name)
        ids = ids or [str(uuid.uuid4()) for _ in texts]
        embeddings = [self._embed(t) for t in texts]
        col.add(documents=texts, embeddings=embeddings,
                metadatas=metadatas, ids=ids)
        return len(texts)

    def search(self, collection_name: str,
               query: str, top_k: int = 5) -> List[Dict]:
        try:
            col = self.get_collection(collection_name)
            count = col.count()
            if count == 0:
                return []
            results = col.query(
                query_embeddings=[self._embed(query)],
                n_results=min(top_k, count),
                include=["documents", "metadatas", "distances"]
            )
            out = []
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            ):
                out.append({
                    "content": doc,
                    "metadata": meta,
                    "relevance_score": round(1 - dist, 4)
                })
            return out
        except Exception as e:
            print(f"[VectorDB] search error: {e}")
            return []

    def list_collections(self) -> List[Dict]:
        return [
            {"name": c.name, "count": c.count()}
            for c in self.client.list_collections()
        ]

    def collection_count(self, name: str) -> int:
        try:
            return self.get_collection(name).count()
        except:
            return 0

    def delete_collection(self, name: str):
        try:
            self.client.delete_collection(self._safe_name(name))
        except:
            pass


# ══════════════════════════════════════════════════════════
#  WEB SCRAPER
# ══════════════════════════════════════════════════════════
class WebScraper:
    """Scrapes clean text content from URLs."""

    HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; BlogAI/1.0)"}

    def scrape(self, url: str) -> Dict[str, Any]:
        try:
            r = requests.get(url, headers=self.HEADERS, timeout=15)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
                tag.decompose()
            title = soup.find("title")
            title_text = title.get_text(strip=True) if title else url
            body = soup.find("main") or soup.find("article") or soup.find("body")
            content = body.get_text(separator=" ", strip=True) if body else ""
            content = " ".join(content.split())
            return {"url": url, "title": title_text,
                    "content": content[:50000], "success": True,
                    "scraped_at": datetime.utcnow().isoformat()}
        except Exception as e:
            return {"url": url, "title": url, "content": "",
                    "error": str(e), "success": False}

    def scrape_many(self, urls: List[str]) -> List[Dict]:
        return [self.scrape(u) for u in urls]


# ══════════════════════════════════════════════════════════
#  RAG ENGINE  (combines Scraper + VectorDB)
# ══════════════════════════════════════════════════════════
class RAGEngine:
    """Main RAG engine: ingest URLs → embed → store → retrieve."""

    def __init__(self):
        self.db      = VectorDatabase(os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db"))
        self.scraper = WebScraper()

    def ingest_urls(self, urls: List[str],
                    collection_name: str, agent_name: str) -> Dict:
        scraped = self.scraper.scrape_many(urls)
        all_chunks, all_meta = [], []
        stats = {"success": 0, "failed": 0, "chunks_added": 0}

        for doc in scraped:
            if not doc["success"] or not doc["content"]:
                stats["failed"] += 1
                continue
            chunks = self.db._chunk(doc["content"])
            for i, chunk in enumerate(chunks):
                all_chunks.append(chunk)
                all_meta.append({
                    "url": doc["url"],
                    "title": doc["title"],
                    "agent": agent_name,
                    "chunk_index": i,
                    "ingested_at": doc["scraped_at"]
                })
            stats["success"] += 1

        if all_chunks:
            added = self.db.add_documents(collection_name, all_chunks, all_meta)
            stats["chunks_added"] = added

        return stats

    def retrieve(self, query: str,
                 collection_name: str, top_k: int = 5) -> str:
        results = self.db.search(collection_name, query, top_k)
        if not results:
            return ""
        parts = []
        for i, r in enumerate(results, 1):
            src = r["metadata"].get("url", "Unknown")
            parts.append(f"[Source {i} — {src}]\n{r['content']}")
        return "\n\n---\n\n".join(parts)
