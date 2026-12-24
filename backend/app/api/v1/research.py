from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database.session import get_db_session
from app.models import User
from app.schemas.research import ResearchReportResponse, ResearchStartRequest
from app.services.research import (
    create_research,
    get_owned_report,
    run_research_report,
    serialize_report,
)

router = APIRouter(prefix="/research", tags=["research"])


@router.post("/start", response_model=ResearchReportResponse, status_code=status.HTTP_202_ACCEPTED)
async def start(payload: ResearchStartRequest, background_tasks: BackgroundTasks, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ResearchReportResponse:
    report = await create_research(session, user, payload)
    background_tasks.add_task(run_research_report, report.id, user.id, payload.document_ids)
    return serialize_report(report)


@router.get("/{research_id}", response_model=ResearchReportResponse)
async def get_report(research_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ResearchReportResponse:
    return serialize_report(await get_owned_report(session, user, research_id))


@router.get("/{research_id}/status", response_model=ResearchReportResponse)
async def status_report(research_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ResearchReportResponse:
    return serialize_report(await get_owned_report(session, user, research_id))
