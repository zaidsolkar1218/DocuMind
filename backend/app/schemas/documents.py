from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)


class CollectionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)


class CollectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    collection_id: str | None
    original_filename: str
    file_type: str
    file_size: int
    processing_status: str
    page_count: int | None
    unit_count: int | None
    extracted_text_size: int | None
    processing_duration_ms: int | None
    processing_warnings: list[str] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    limit: int
    offset: int


class DashboardSummary(BaseModel):
    documents_total: int
    documents_processed: int
    documents_processing: int
    documents_failed: int
    storage_used: int
    conversations_total: int
    ai_requests: int
    file_type_counts: dict[str, int]
    recent_uploads: list[DocumentResponse]

