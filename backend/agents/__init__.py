"""
backend/agents/__init__.py
6 Specialized AI Agents + AgentOrchestrator pipeline
"""

import os
import json
from typing import List, Dict, Any, Optional, Callable
from openai import OpenAI
from backend.rag import RAGEngine


# ══════════════════════════════════════════════════════════
#  BASE AGENT
# ══════════════════════════════════════════════════════════
class BaseAgent:
    def __init__(self, name: str, model: str = "gpt-4o"):
        self.name   = name
        self.model  = model
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.rag    = RAGEngine()

    def _llm(self, system: str, user: str,
             max_tokens: int = 2000, temp: float = 0.7) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": user}
            ],
            max_tokens=max_tokens,
            temperature=temp
        )
        return resp.choices[0].message.content or ""

    def _log(self, context: Dict, status: str = "completed", note: str = ""):
        context.setdefault("agent_log", []).append({
            "agent": self.name, "status": status, "note": note
        })

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError


# ══════════════════════════════════════════════════════════
#  AGENT 1 — URL SCRAPER
# ══════════════════════════════════════════════════════════
class URLScraperAgent(BaseAgent):
    """Scrapes user-provided URLs and adds context to the pipeline."""

    def __init__(self, model: str = "gpt-4o"):
        super().__init__("URL Scraper Agent", model)

    def run(self, context: Dict) -> Dict:
        urls = context.get("url_sources", [])
        topic = context.get("topic", "")

        if not urls:
            self._log(context, "skipped", "no URLs provided")
            return context

        scraped = []
        sources = []
        for url in urls[:5]:
            doc = self.rag.scraper.scrape(url)
            if doc["success"] and doc["content"]:
                scraped.append(f"[{doc['title']}]\n{doc['content'][:2000]}")
                sources.append(url)

        if scraped:
            summary = self._llm(
                system="Summarize web page content relevant to the blog topic. Be concise.",
                user=f"Topic: {topic}\n\nScraped content:\n{chr(10).join(scraped[:3])}",
                max_tokens=800
            )
            existing = context.get("rag_context", "")
            context["rag_context"] = (
                f"{existing}\n\n[URL Scraped Insights]\n{summary}" if existing else summary
            )
            context.setdefault("sources", []).extend(sources)

        self._log(context, "completed", f"scraped {len(sources)} URLs")
        return context


# ══════════════════════════════════════════════════════════
#  AGENT 2 — RESEARCH
# ══════════════════════════════════════════════════════════
class ResearchAgent(BaseAgent):
    """Retrieves context from ChromaDB via RAG and compiles research notes."""

    def __init__(self, model: str = "gpt-4o", collection: str = "general"):
        super().__init__("Research Agent", model)
        self.collection = collection

    def run(self, context: Dict) -> Dict:
        topic    = context.get("topic", "")
        keywords = context.get("keywords", [])
        query    = f"{topic} {' '.join(keywords)}"

        rag_ctx = self.rag.retrieve(query, self.collection, top_k=5)
        extra   = context.get("rag_context", "")
        combined = f"{rag_ctx}\n\n{extra}".strip()

        notes = self._llm(
            system="""You are an expert research analyst. Analyze the topic and compile 
            structured research notes covering: key facts, statistics, subtopics, 
            audience considerations, and unique angles.""",
            user=f"""Research this blog topic:

Topic: {topic}
Keywords: {', '.join(keywords)}

Context from knowledge base:
{combined if combined else 'Use your training knowledge.'}

Provide structured research notes with:
1. Key facts and statistics
2. Main subtopics to cover
3. Target audience insights
4. Unique angles or perspectives
5. Supporting examples""",
            max_tokens=1500
        )

        context["research_notes"] = notes
        context["rag_context"]    = combined
        self._log(context, "completed",
                  f"RAG chunks used: {len(rag_ctx.split('---'))}")
        return context


# ══════════════════════════════════════════════════════════
#  AGENT 3 — SEO
# ══════════════════════════════════════════════════════════
class SEOAgent(BaseAgent):
    """Generates SEO strategy: title, meta, keywords, heading structure."""

    def __init__(self, model: str = "gpt-4o"):
        super().__init__("SEO Agent", model)

    def run(self, context: Dict) -> Dict:
        topic    = context.get("topic", "")
        keywords = context.get("keywords", [])
        notes    = context.get("research_notes", "")[:1000]

        raw = self._llm(
            system="You are an expert SEO strategist. Return ONLY valid JSON, no markdown.",
            user=f"""Create SEO strategy for:

Topic: {topic}
Keywords: {', '.join(keywords)}
Research notes: {notes}

Return JSON:
{{
  "seo_title": "optimized title 50-60 chars",
  "meta_description": "compelling meta 150-160 chars",
  "primary_keyword": "main keyword",
  "secondary_keywords": ["kw1", "kw2", "kw3"],
  "lsi_keywords": ["related1", "related2"],
  "heading_structure": [
    {{"h2": "Section Title", "h3s": ["sub1", "sub2"]}}
  ],
  "slug": "url-slug-suggestion"
}}""",
            max_tokens=700,
            temp=0.3
        )

        try:
            clean = raw.replace("```json", "").replace("```", "").strip()
            seo = json.loads(clean)
        except:
            seo = {
                "seo_title": topic,
                "meta_description": f"Learn about {topic}",
                "primary_keyword": keywords[0] if keywords else topic,
                "secondary_keywords": keywords,
                "lsi_keywords": [],
                "heading_structure": [],
                "slug": topic.lower().replace(" ", "-")
            }

        context["seo_data"] = seo
        self._log(context, "completed",
                  f"title: {seo.get('seo_title','')[:40]}")
        return context


# ══════════════════════════════════════════════════════════
#  AGENT 4 — WRITER
# ══════════════════════════════════════════════════════════
class WriterAgent(BaseAgent):
    """Generates the full blog post using research + SEO structure."""

    def __init__(self, model: str = "gpt-4o"):
        super().__init__("Writer Agent", model)

    def run(self, context: Dict) -> Dict:
        topic    = context.get("topic", "")
        notes    = context.get("research_notes", "")
        seo      = context.get("seo_data", {})
        tone     = context.get("tone", "professional")
        length   = context.get("target_length", 1000)
        lang     = context.get("language", "en")
        rag_ctx  = context.get("rag_context", "")
        headings = seo.get("heading_structure", [])
        title    = seo.get("seo_title", topic)

        content = self._llm(
            system=f"""You are a professional blog writer. Write engaging, well-structured 
            content in a {tone} tone. Target ~{length} words. Write in language code: {lang}.
            Use markdown for headings (##, ###) and formatting. Start directly with the blog content.""",
            user=f"""Write a complete blog post:

Title: {title}
Topic: {topic}
Target: {length} words | Tone: {tone}

Research Notes:
{notes[:2000]}

Heading Structure:
{json.dumps(headings, indent=2) if headings else "Create appropriate H2/H3 headings"}

Supporting Context:
{rag_ctx[:1500] if rag_ctx else "Use your knowledge"}

Write the COMPLETE blog with:
- Strong hook introduction
- Well-structured body following the headings
- Real examples and actionable insights
- Compelling conclusion with call-to-action
- Natural keyword integration""",
            max_tokens=4000,
            temp=0.8
        )

        context["blog_content"] = content
        self._log(context, "completed",
                  f"~{len(content.split())} words written")
        return context


# ══════════════════════════════════════════════════════════
#  AGENT 5 — EDITOR
# ══════════════════════════════════════════════════════════
class EditorAgent(BaseAgent):
    """Polishes the blog: grammar, flow, consistency, readability."""

    def __init__(self, model: str = "gpt-4o"):
        super().__init__("Editor Agent", model)

    def run(self, context: Dict) -> Dict:
        draft = context.get("blog_content", "")
        tone  = context.get("tone", "professional")

        polished = self._llm(
            system=f"""You are a professional editor. Improve this blog for:
- Grammar and clarity
- Flow and readability
- Consistent {tone} tone
- Smooth transitions between sections
- Engagement and value delivery

Return ONLY the improved blog content in markdown. No commentary.""",
            user=f"Edit and improve this blog:\n\n{draft}",
            max_tokens=4000,
            temp=0.4
        )

        context["blog_content"] = polished
        self._log(context, "completed")
        return context


# ══════════════════════════════════════════════════════════
#  AGENT 6 — FACT CHECKER
# ══════════════════════════════════════════════════════════
class FactCheckerAgent(BaseAgent):
    """Verifies claims, adds hedging language, ensures accuracy."""

    def __init__(self, model: str = "gpt-4o"):
        super().__init__("Fact Checker Agent", model)

    def run(self, context: Dict) -> Dict:
        draft = context.get("blog_content", "")

        checked = self._llm(
            system="""You are a rigorous fact-checker. Review the blog and:
1. Flag any potentially inaccurate or unverifiable statistics
2. Add appropriate hedging language where needed ("according to reports", "studies suggest")
3. Ensure all claims are properly qualified
4. Keep the content trustworthy and accurate
Return ONLY the fact-checked blog in markdown.""",
            user=f"Fact-check this blog:\n\n{draft}",
            max_tokens=4000,
            temp=0.3
        )

        context["blog_content"] = checked
        self._log(context, "completed")
        return context


# ══════════════════════════════════════════════════════════
#  AGENT ORCHESTRATOR
# ══════════════════════════════════════════════════════════
AGENT_REGISTRY = {
    "url_scraper":  URLScraperAgent,
    "research":     ResearchAgent,
    "seo":          SEOAgent,
    "writer":       WriterAgent,
    "editor":       EditorAgent,
    "fact_checker": FactCheckerAgent,
}

DEFAULT_PIPELINE = ["url_scraper", "research", "seo", "writer", "editor"]


class AgentOrchestrator:
    """Runs the multi-agent pipeline in sequence."""

    def __init__(self, model: str = "gpt-4o", collection: str = "general"):
        self.model      = model
        self.collection = collection

    def run(
        self,
        topic: str,
        keywords: List[str] = None,
        tone: str = "professional",
        target_length: int = 1000,
        language: str = "en",
        url_sources: List[str] = None,
        agent_chain: List[str] = None,
        on_progress: Optional[Callable[[int, str], None]] = None
    ) -> Dict[str, Any]:

        pipeline = agent_chain or DEFAULT_PIPELINE
        context  = {
            "topic":         topic,
            "keywords":      keywords or [],
            "tone":          tone,
            "target_length": target_length,
            "language":      language,
            "url_sources":   url_sources or [],
            "agent_log":     [],
            "sources":       []
        }

        total = len(pipeline)
        for i, agent_key in enumerate(pipeline):
            AgentClass = AGENT_REGISTRY.get(agent_key)
            if not AgentClass:
                continue

            if on_progress:
                pct = int((i / total) * 90)
                label = agent_key.replace("_", " ").title()
                on_progress(pct, f"Running {label} Agent...")

            try:
                if agent_key == "research":
                    agent = AgentClass(model=self.model,
                                       collection=self.collection)
                else:
                    agent = AgentClass(model=self.model)
                context = agent.run(context)
            except Exception as e:
                context["agent_log"].append({
                    "agent": agent_key, "status": "error", "note": str(e)
                })

        if on_progress:
            on_progress(100, "Generation complete!")

        return context
