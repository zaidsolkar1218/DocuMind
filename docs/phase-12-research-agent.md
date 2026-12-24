# Phase 12 — AI Research Agent

## Implemented

- Persisted research reports with queued, processing, completed, and failed states.
- `POST /api/v1/research/start` background workflow entrypoint.
- `GET /api/v1/research/{research_id}` report retrieval.
- `GET /api/v1/research/{research_id}/status` progress polling.
- LangGraph workflow boundary with four explicit nodes:
  1. Question planning.
  2. Multi-query document retrieval.
  3. Evidence synthesis.
  4. Citation validation.
- Research-agent mode in the analysis workspace with progress polling and report rendering.

## Evidence guarantees

The workflow searches only authenticated user-selected documents. Synthesis findings without a citation that matches retrieved evidence are removed before the report is persisted. Contradictions and limitations are represented as separate report sections.

## Configuration

Phase 12 adds:

```text
langgraph>=0.2,<1.0
```

The workflow imports LangGraph lazily so the rest of the application remains importable when the optional dependency is absent. A live report requires LangGraph, ChromaDB/Sentence Transformers, the Google Gen AI SDK, and `GEMINI_API_KEY`.

## Verification

Tests cover query-plan prompt construction and removal of unsupported findings without requiring external models or services. The complete backend suite, Ruff, frontend TypeScript checks, and production build pass.

## Known limitations

- Report processing currently runs through FastAPI background tasks; a durable Celery/Redis worker is still a production-hardening step.
- Research report export to PDF/DOCX is not yet included.
- The local environment has not completed the large ML dependency installation, so live multi-step generation remains an environment validation task.
