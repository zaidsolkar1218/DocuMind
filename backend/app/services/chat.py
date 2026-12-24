from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models import Conversation, Document, Message, MessageCitation, User
from app.schemas.chat import (
    ConversationCreate,
    ConversationResponse,
    ConversationSummary,
    MessageCreate,
    MessageResponse,
)
from app.services.rag import answer_question


async def get_owned_conversation(session: AsyncSession, user: User, conversation_id: str) -> Conversation:
    conversation = await session.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id))
    if not conversation:
        raise AppError(404, "conversation_not_found", "The conversation was not found.")
    return conversation


async def create_conversation(session: AsyncSession, user: User, payload: ConversationCreate) -> Conversation:
    conversation = Conversation(user_id=user.id, title=(payload.title or "New conversation").strip() or "New conversation")
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return conversation


async def list_conversations(session: AsyncSession, user: User, limit: int = 50, offset: int = 0) -> list[ConversationSummary]:
    conversations = await session.scalars(select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc(), Conversation.created_at.desc()).offset(offset).limit(limit))
    return [ConversationSummary.model_validate(item, from_attributes=True) for item in conversations]


async def serialize_conversation(session: AsyncSession, conversation: Conversation) -> ConversationResponse:
    messages = list(await session.scalars(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at.asc())))
    message_ids = [message.id for message in messages]
    citations_by_message: dict[str, list[MessageCitation]] = {}
    if message_ids:
        citations = await session.scalars(select(MessageCitation).where(MessageCitation.message_id.in_(message_ids)))
        for citation in citations:
            citations_by_message.setdefault(citation.message_id, []).append(citation)
    citation_ids = [citation.document_id for items in citations_by_message.values() for citation in items]
    document_names = {}
    if citation_ids:
        documents = await session.scalars(select(Document).where(Document.id.in_(citation_ids), Document.user_id == conversation.user_id))
        document_names = {document.id: document.original_filename for document in documents}
    response_messages = []
    for message in messages:
        response_messages.append(MessageResponse(id=message.id, role=message.role, content=message.content, created_at=message.created_at, citations=[_citation_response(item, document_names.get(item.document_id, "Source document")) for item in citations_by_message.get(message.id, [])]))
    return ConversationResponse(id=conversation.id, title=conversation.title, created_at=conversation.created_at, updated_at=conversation.updated_at, messages=response_messages)


def _citation_response(citation: MessageCitation, document_name: str):
    from app.schemas.rag import CitationResponse

    return CitationResponse(chunk_id=citation.chunk_id, document_id=citation.document_id, document_name=document_name, excerpt=citation.excerpt, page_number=citation.page_number, source_location=citation.source_location or {})


async def send_message(session: AsyncSession, user: User, conversation_id: str, payload: MessageCreate) -> tuple[Conversation, MessageResponse]:
    conversation = await get_owned_conversation(session, user, conversation_id)
    prior_messages = list(await session.scalars(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at.desc()).limit(8)))
    prior_messages.reverse()
    user_message = Message(conversation_id=conversation.id, role="user", content=payload.content.strip())
    session.add(user_message)
    await session.flush()
    history = "\n".join(f"{message.role}: {message.content}" for message in prior_messages)
    contextual_question = f"Conversation context:\n{history}\n\nCurrent question:\n{payload.content}" if history else payload.content
    result = await answer_question(session, user.id, contextual_question, payload.top_k, payload.document_ids)
    assistant_message = Message(conversation_id=conversation.id, role="assistant", content=result.answer)
    session.add(assistant_message)
    await session.flush()
    for citation in result.citations:
        session.add(MessageCitation(message_id=assistant_message.id, document_id=citation.document_id, chunk_id=citation.chunk_id, page_number=citation.page_number, excerpt=citation.excerpt, source_location=citation.source_location))
    if conversation.title == "New conversation":
        conversation.title = payload.content.strip()[:255]
    conversation.updated_at = datetime.now(UTC)
    await session.commit()
    return conversation, MessageResponse(id=assistant_message.id, role="assistant", content=assistant_message.content, created_at=assistant_message.created_at, citations=result.citations)


async def rename_conversation(session: AsyncSession, user: User, conversation_id: str, title: str) -> Conversation:
    conversation = await get_owned_conversation(session, user, conversation_id)
    conversation.title = title.strip()
    conversation.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(conversation)
    return conversation


async def delete_conversation(session: AsyncSession, user: User, conversation_id: str) -> None:
    conversation = await get_owned_conversation(session, user, conversation_id)
    await session.delete(conversation)
    await session.commit()
