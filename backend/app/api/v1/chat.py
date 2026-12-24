import json

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database.session import get_db_session
from app.models import User
from app.schemas.chat import (
    ConversationCreate,
    ConversationRename,
    ConversationResponse,
    ConversationSummary,
    MessageCreate,
    MessageResponse,
)
from app.services.chat import (
    create_conversation,
    delete_conversation,
    list_conversations,
    rename_conversation,
    send_message,
    serialize_conversation,
)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/conversations", response_model=ConversationSummary, status_code=status.HTTP_201_CREATED)
async def create(payload: ConversationCreate, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ConversationSummary:
    conversation = await create_conversation(session, user, payload)
    return ConversationSummary.model_validate(conversation, from_attributes=True)


@router.get("/conversations", response_model=list[ConversationSummary])
async def list_all(limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0), user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> list[ConversationSummary]:
    return await list_conversations(session, user, limit, offset)


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_one(conversation_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ConversationResponse:
    from app.services.chat import get_owned_conversation

    conversation = await get_owned_conversation(session, user, conversation_id)
    return await serialize_conversation(session, conversation)


@router.patch("/conversations/{conversation_id}", response_model=ConversationSummary)
async def rename(conversation_id: str, payload: ConversationRename, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ConversationSummary:
    conversation = await rename_conversation(session, user, conversation_id, payload.title)
    return ConversationSummary.model_validate(conversation, from_attributes=True)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove(conversation_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> None:
    await delete_conversation(session, user, conversation_id)


@router.post("/conversations/{conversation_id}/messages", response_model=MessageResponse)
async def message(conversation_id: str, payload: MessageCreate, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> MessageResponse:
    _, response = await send_message(session, user, conversation_id, payload)
    return response


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(conversation_id: str, payload: MessageCreate, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> StreamingResponse:
    _, response = await send_message(session, user, conversation_id, payload)

    async def events():
        words = response.content.split(" ")
        for index, word in enumerate(words):
            yield f"data: {json.dumps({'type': 'token', 'content': word + (' ' if index < len(words) - 1 else '')})}\n\n"
        yield f"data: {json.dumps({'type': 'complete', 'message': response.model_dump(mode='json')})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
