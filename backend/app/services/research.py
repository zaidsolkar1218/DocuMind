import json
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.research import run_research
from app.core.errors import AppError
from app.database.session import SessionLocal
from app.models import Document, ResearchReport, User
from app.schemas.research import ResearchReportResponse, ResearchStartRequest

logger = logging.getLogger(__name__)


async def create_research(session: AsyncSession, user: User, request: ResearchStartRequest) -> ResearchReport:
    documents = list(await session.scalars(select(Document).where(Document.id.in_(request.document_ids), Document.user_id == user.id)))
    if len(documents) != len(set(request.document_ids)):
        raise AppError(404, "document_not_found", "One or more research documents were not found.")
    report = ResearchReport(user_id=user.id, title=request.title.strip(), research_question=request.research_question.strip(), status="queued")
    session.add(report)
    await session.commit()
    await session.refresh(report)
    return report


def serialize_report(report: ResearchReport) -> ResearchReportResponse:
    content = None
    if report.report_content:
        try:
            content = json.loads(report.report_content)
        except json.JSONDecodeError:
            content = {"text": report.report_content}
    return ResearchReportResponse(id=report.id, title=report.title, research_question=report.research_question, status=report.status, report_content=content, created_at=report.created_at, updated_at=report.updated_at)


async def get_owned_report(session: AsyncSession, user: User, report_id: str) -> ResearchReport:
    report = await session.scalar(select(ResearchReport).where(ResearchReport.id == report_id, ResearchReport.user_id == user.id))
    if not report:
        raise AppError(404, "research_not_found", "The research report was not found.")
    return report


async def run_research_report(report_id: str, user_id: str, document_ids: list[str]) -> None:
    async with SessionLocal() as session:
        report = await session.scalar(select(ResearchReport).where(ResearchReport.id == report_id, ResearchReport.user_id == user_id))
        if not report:
            return
        report.status = "processing"
        await session.commit()
        try:
            state = await run_research(report.research_question, user_id, document_ids)
            synthesis = state.get("synthesis")
            if not synthesis or not synthesis.findings:
                raise RuntimeError("Research synthesis did not contain verified findings.")
            report.report_content = json.dumps({"objective": state["plan"].objective, **synthesis.model_dump()}, ensure_ascii=False)
            report.status = "completed"
            await session.commit()
        except Exception as error:
            logger.exception("Research workflow failed", extra={"research_id": report_id})
            report.status = "failed"
            report.report_content = json.dumps({"error": str(error)})
            await session.commit()
