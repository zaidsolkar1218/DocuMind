# Phase 3 Backend Foundation

Phase 3 establishes the relational backend foundation for DocuMind AI.

## Included

- Async SQLAlchemy engine and session factory.
- PostgreSQL production URL support.
- SQLite fallback for local tests when PostgreSQL is unavailable.
- Normalized models for users, documents, units, chunks, conversations, processing jobs, AI usage and exports.
- Generic async repository primitive.
- Alembic configuration and initial schema migration.
- Database-aware readiness endpoint.
- Consistent application, HTTP and validation error envelopes.

## Migration commands

From `backend/`:

```powershell
python -m alembic upgrade head
python -m alembic check
```

The initial migration registers the complete Phase 3 metadata schema. Future schema changes should use new Alembic revisions rather than editing the initial revision.

