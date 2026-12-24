# Phase 10 — Persistent AI Chat

## Implemented

- Conversation create, list, retrieve, rename, and delete APIs.
- Message persistence in PostgreSQL/SQLite through the existing `conversations`, `messages`, and `message_citations` tables.
- Ownership checks on every conversation operation.
- Context window limited to the latest eight messages before a new RAG query.
- Assistant citations persisted with each assistant message.
- SSE endpoint:

  `POST /api/v1/chat/conversations/{conversation_id}/messages/stream`

- React chat workspace with conversation history, source selection, message rendering, citation cards, loading state, errors, and responsive layout.

## Chat flow

1. The authenticated user selects a conversation and optional processed documents.
2. The user message is persisted.
3. Recent conversation history is included as bounded context.
4. Phase 9 RAG retrieval and grounded generation run.
5. The assistant response and verified citations are persisted.
6. The response is emitted as SSE token events followed by a completion event.

## Security

Conversation queries always include `conversation.user_id == authenticated_user.id`. A conversation ID from another account therefore returns `404` and cannot be renamed, read, deleted, or messaged.

## Verification

- Backend ownership integration test.
- Existing RAG, authentication, document, and processing tests.
- Frontend TypeScript lint and production build.

## Known limitation

The current Gemini adapter returns a structured response in one provider call. The SSE endpoint streams the persisted answer in chunks after generation, which gives the client a stable streaming contract. Native provider-token streaming and cancellation are intentionally deferred for a later optimization.
