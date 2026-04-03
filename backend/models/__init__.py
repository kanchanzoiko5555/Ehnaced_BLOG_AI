"""
backend/models/__init__.py
All Pydantic request/response models for BlogAI
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime


# ── Enums ──────────────────────────────────────────────────
class AIModel(str, Enum):
    GPT_4O      = "gpt-4o"
    GPT_4       = "gpt-4"
    GPT_35      = "gpt-3.5-turbo"
    GPT_4O_MINI = "gpt-4o-mini"


class BlogTone(str, Enum):
    PROFESSIONAL = "professional"
    CASUAL       = "casual"
    ACADEMIC     = "academic"
    CREATIVE     = "creative"
    PERSUASIVE   = "persuasive"
    INFORMATIVE  = "informative"


class AgentType(str, Enum):
    RESEARCH     = "research"
    SEO          = "seo"
    WRITER       = "writer"
    EDITOR       = "editor"
    FACT_CHECKER = "fact_checker"
    URL_SCRAPER  = "url_scraper"


# ── Request Models ─────────────────────────────────────────
class BlogGenerateRequest(BaseModel):
    topic:        str            = Field(..., min_length=5)
    keywords:     List[str]      = Field(default=[])
    ai_model:     AIModel        = Field(default=AIModel.GPT_4O)
    tone:         BlogTone       = Field(default=BlogTone.PROFESSIONAL)
    target_length: int           = Field(default=1000, ge=500, le=3000)
    language:     str            = Field(default="en")
    use_rag:      bool           = Field(default=True)
    url_sources:  List[str]      = Field(default=[])
    agent_chain:  List[AgentType] = Field(
        default=[AgentType.URL_SCRAPER, AgentType.RESEARCH,
                 AgentType.SEO, AgentType.WRITER, AgentType.EDITOR]
    )


class URLIngestRequest(BaseModel):
    urls:        List[str] = Field(...)
    agent_name:  str       = Field(...)
    description: Optional[str] = None


class AgentCreateRequest(BaseModel):
    name:          str            = Field(..., min_length=2)
    agent_type:    AgentType
    description:   str
    url_sources:   List[str]      = Field(default=[])
    system_prompt: Optional[str]  = None


# ── Response Models ────────────────────────────────────────
class BlogPost(BaseModel):
    id:           str
    title:        str
    content:      str
    topic:        str
    keywords:     List[str]
    ai_model:     str
    tone:         str
    word_count:   int
    language:     str
    sources:      List[str]       = []
    created_at:   datetime
    metadata:     Dict[str, Any]  = {}


class AgentInfo(BaseModel):
    id:              str
    name:            str
    agent_type:      str
    description:     str
    url_sources:     List[str]
    collection_name: str
    documents_count: int
    created_at:      str
    status:          str = "active"


class GenerationStatus(BaseModel):
    job_id:        str
    status:        str
    progress:      int
    current_agent: Optional[str] = None
    message:       str = ""
    result:        Optional[Dict] = None
