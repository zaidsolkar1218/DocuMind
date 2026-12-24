from pydantic import BaseModel, Field


class CitationReference(BaseModel):
    chunk_id: str = Field(min_length=1)
    excerpt: str = Field(min_length=1, max_length=1000)


class GroundedAnswer(BaseModel):
    answer: str = Field(min_length=1)
    confidence: str = Field(default="unknown", pattern="^(high|medium|low|unknown)$")
    citations: list[CitationReference] = Field(default_factory=list)


class RAGQueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = Field(default=None, max_length=50)


class CitationResponse(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    excerpt: str
    page_number: int | None = None
    section_title: str | None = None
    source_location: dict[str, int | str | None]


class RAGQueryResponse(BaseModel):
    question: str
    answer: str
    confidence: str
    citations: list[CitationResponse]
    retrieved_count: int
    model: str | None = None
