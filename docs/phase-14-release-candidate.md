# Phase 14 — Optimization and Release Candidate

## Implemented

- Added composite indexes for:
  - user/document chunk lookup;
  - user/conversation recency listing;
  - conversation message chronology;
  - user/research status filtering.
- Moved semantic embedding/vector work off the FastAPI event loop.
- Added conversation pagination with `limit` and `offset`.
- Added React Query defaults for stale data reuse and bounded retries.
- Added release-contract tests for OpenAPI route registration and authentication guards.
- Re-ran migrations, backend tests, lint, and production frontend build.

## Verification results

- Ruff: passed.
- Backend tests: 24 passed.
- Alembic upgrade to head: passed, including migration `0004_performance_indexes`.
- Frontend TypeScript lint: passed.
- Frontend production build: passed.

## Performance notes

The repository now has the main query indexes needed for ownership and chronology paths. Actual vector/LLM latency benchmarking remains environment-dependent because the local machine does not have a working PyTorch/ChromaDB/Gemini runtime. No latency numbers are claimed without those services.

## Release-candidate limitations

- Rate limiting is process-local and should use Redis in a multi-instance deployment.
- Long-running research and ingestion use FastAPI background tasks rather than a durable worker queue.
- Native Gemini token streaming and cancellation remain future improvements.
- Browser end-to-end testing with Playwright has not run because no browser test project is configured yet.
