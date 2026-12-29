from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)


class KnowledgeBaseOut(BaseModel):
    id: str
    tenant_id: str
    name: str
    description: str
    document_count: int = 0
    created_at: datetime
    updated_at: datetime


class DocumentOut(BaseModel):
    id: str
    knowledge_base_id: str
    filename: str
    content_type: str
    size_bytes: int
    chunk_count: int
    status: str
    created_at: datetime


class Citation(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    score: float | None = None
    snippet: str
    page: int | None = None


class ChatRequest(BaseModel):
    knowledge_base_id: str
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = None
    stream: bool = False


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: list[Citation] = Field(default_factory=list)
    created_at: datetime


class ConversationOut(BaseModel):
    id: str
    knowledge_base_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut] = Field(default_factory=list)


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    citations: list[Citation]
    rewritten_query: str | None = None
    retrieved_chunks: int = 0


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    environment: str
