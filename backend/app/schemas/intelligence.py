from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.rag import CitationReference


class SummaryRequest(BaseModel):
    summary_type: Literal["quick", "detailed", "executive", "technical", "key_findings", "risks", "study_notes"] = "quick"
    length: Literal["short", "medium", "long"] = "medium"


class SummaryOutput(BaseModel):
    summary: str = Field(min_length=1)
    key_points: list[str] = Field(default_factory=list)
    citations: list[CitationReference] = Field(default_factory=list)


class SummaryResponse(SummaryOutput):
    document_id: str
    document_name: str
    model: str | None = None


class ExtractionRequest(BaseModel):
    extraction_type: str = Field(min_length=1, max_length=128)
    fields: dict[str, str] = Field(min_length=1, max_length=30)


class ExtractionOutput(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)
    citations: list[CitationReference] = Field(default_factory=list)


class ExtractionResponse(ExtractionOutput):
    id: str
    document_id: str
    extraction_type: str
    created_at: str | None = None


class ComparisonRequest(BaseModel):
    document_ids: list[str] = Field(min_length=2, max_length=5)
    focus: str = Field(default="Identify the most important similarities, differences, contradictions, and numerical changes.", max_length=1000)


class NumericComparison(BaseModel):
    label: str
    values: dict[str, str] = Field(default_factory=dict)


class ComparisonOutput(BaseModel):
    summary: str
    similarities: list[str] = Field(default_factory=list)
    differences: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    numeric_comparison: list[NumericComparison] = Field(default_factory=list)
    citations: list[CitationReference] = Field(default_factory=list)


class ComparisonResponse(ComparisonOutput):
    document_ids: list[str]
    model: str | None = None


class ExportRequest(BaseModel):
    source_type: Literal["extraction"]
    source_id: str
    format: Literal["json", "csv", "xlsx"] = "json"


class ExportResponse(BaseModel):
    id: str
    source_type: str
    format: str
    status: str
    download_url: str | None = None
