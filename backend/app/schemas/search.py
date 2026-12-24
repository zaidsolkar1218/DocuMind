from pydantic import BaseModel, Field


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = Field(default=None, max_length=50)


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    text: str
    score: float
    page_number: int | None = None
    section_title: str | None = None


class SemanticSearchResponse(BaseModel):
    query: str
    results: list[SearchResult]

