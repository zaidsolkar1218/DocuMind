from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.rag import CitationReference


class ResearchStartRequest(BaseModel):
    title: str = Field(default="Research report", min_length=1, max_length=255)
    research_question: str = Field(min_length=5, max_length=2000)
    document_ids: list[str] = Field(min_length=1, max_length=10)


class ResearchReportResponse(BaseModel):
    id: str
    title: str
    research_question: str
    status: str
    report_content: dict | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ResearchPlan(BaseModel):
    objective: str
    queries: list[str] = Field(min_length=1, max_length=5)


class ResearchFinding(BaseModel):
    statement: str
    evidence: str
    citations: list[CitationReference] = Field(default_factory=list)


class ResearchSynthesis(BaseModel):
    executive_summary: str
    findings: list[ResearchFinding] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    conclusion: str
