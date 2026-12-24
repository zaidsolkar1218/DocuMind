from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database.session import get_db_session
from app.models import AIUsage, Conversation, Document, User
from app.schemas.documents import DashboardSummary, DocumentResponse

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def summary(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> DashboardSummary:
    base = select(Document).where(Document.user_id == user.id)
    total = int(await session.scalar(select(func.count(Document.id)).where(Document.user_id == user.id)) or 0)
    processed = int(await session.scalar(select(func.count(Document.id)).where(Document.user_id == user.id, Document.processing_status == "completed")) or 0)
    processing = int(await session.scalar(select(func.count(Document.id)).where(Document.user_id == user.id, Document.processing_status.in_(["uploaded", "processing"]))) or 0)
    failed = int(await session.scalar(select(func.count(Document.id)).where(Document.user_id == user.id, Document.processing_status == "failed")) or 0)
    storage_used = int(await session.scalar(select(func.coalesce(func.sum(Document.file_size), 0)).where(Document.user_id == user.id)) or 0)
    conversations = int(await session.scalar(select(func.count(Conversation.id)).where(Conversation.user_id == user.id)) or 0)
    ai_requests = int(await session.scalar(select(func.count(AIUsage.id)).where(AIUsage.user_id == user.id)) or 0)
    type_rows = await session.execute(select(Document.file_type, func.count(Document.id)).where(Document.user_id == user.id).group_by(Document.file_type))
    recent = await session.scalars(base.order_by(Document.created_at.desc()).limit(5))
    return DashboardSummary(
        documents_total=total,
        documents_processed=processed,
        documents_processing=processing,
        documents_failed=failed,
        storage_used=storage_used,
        conversations_total=conversations,
        ai_requests=ai_requests,
        file_type_counts={file_type: int(count) for file_type, count in type_rows},
        recent_uploads=[DocumentResponse.model_validate(document) for document in recent],
    )
