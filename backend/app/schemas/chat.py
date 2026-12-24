from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.rag import CitationResponse


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)


class ConversationRename(BaseModel):
    title: str = Field(min_length=1, max_length=255)


class MessageCreate(BaseModel):
    content: str = Field(min_length=2, max_length=2000)
    document_ids: list[str] | None = Field(default=None, max_length=50)
    top_k: int = Field(default=5, ge=1, le=20)


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime | None = None
    citations: list[CitationResponse] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ConversationResponse(ConversationSummary):
    messages: list[MessageResponse] = Field(default_factory=list)
