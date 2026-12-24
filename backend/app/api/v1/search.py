from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.v1.auth import get_current_user
from app.database.session import get_db_session
from app.models import User
from app.schemas.search import SemanticSearchRequest, SemanticSearchResponse
from app.services.search import semantic_search

router = APIRouter(prefix="/search", tags=["search"])


@router.post("/semantic", response_model=SemanticSearchResponse)
async def semantic(payload: SemanticSearchRequest, user: User = Depends(get_current_user), _: AsyncSession = Depends(get_db_session)) -> SemanticSearchResponse:
    results = await run_in_threadpool(semantic_search, user.id, payload.query, payload.top_k, payload.document_ids)
    return SemanticSearchResponse(query=payload.query, results=results)

