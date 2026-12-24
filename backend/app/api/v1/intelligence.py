from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database.session import get_db_session
from app.models import User
from app.schemas.intelligence import (
    ComparisonRequest,
    ComparisonResponse,
    ExtractionRequest,
    ExtractionResponse,
    SummaryRequest,
    SummaryResponse,
)
from app.services.intelligence import compare_documents, extract_information, summarize_document

router = APIRouter(tags=["document-intelligence"])


@router.post("/documents/{document_id}/summarize", response_model=SummaryResponse)
async def summarize(document_id: str, payload: SummaryRequest, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> SummaryResponse:
    return await summarize_document(session, user, document_id, payload)


@router.post("/documents/{document_id}/extract", response_model=ExtractionResponse)
async def extract(document_id: str, payload: ExtractionRequest, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ExtractionResponse:
    return await extract_information(session, user, document_id, payload)


@router.post("/comparison/create", response_model=ComparisonResponse)
async def compare(payload: ComparisonRequest, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ComparisonResponse:
    return await compare_documents(session, user, payload.document_ids, payload.focus)
