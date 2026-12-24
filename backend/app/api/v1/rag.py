from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database.session import get_db_session
from app.models import User
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse
from app.services.rag import answer_question

router = APIRouter(prefix="/rag", tags=["rag"])


@router.post("/query", response_model=RAGQueryResponse)
async def query(payload: RAGQueryRequest, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> RAGQueryResponse:
    return await answer_question(session, user.id, payload.question, payload.top_k, payload.document_ids)
