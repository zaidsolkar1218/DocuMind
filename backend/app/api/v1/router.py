from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.collections import router as collections_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.documents import router as documents_router
from app.api.v1.exports import router as exports_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.rag import router as rag_router
from app.api.v1.research import router as research_router
from app.api.v1.search import router as search_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(chat_router)
router.include_router(dashboard_router)
router.include_router(collections_router)
router.include_router(documents_router)
router.include_router(intelligence_router)
router.include_router(exports_router)
router.include_router(search_router)
router.include_router(rag_router)
router.include_router(research_router)


@router.get("/health", tags=["system"])
async def api_health() -> dict[str, str]:
    return {"status": "ok", "api_version": "v1"}

