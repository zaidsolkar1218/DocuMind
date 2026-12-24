# DocuMind AI Deployment

## Architecture

The production Compose stack contains:

- PostgreSQL for relational data.
- Redis reserved for durable background-job coordination and future distributed rate limiting.
- FastAPI backend with automatic Alembic migration on startup.
- React/Vite production build served by Nginx.
- Persistent storage volumes for uploaded files and embedded ChromaDB data.

The current Chroma adapter uses ChromaDB's persistent local client inside the backend container. The `chroma_data` volume is therefore required for vector persistence; a separate Chroma HTTP service is not used by the current implementation.

## Required configuration

Copy `.env.example` to `.env` and set at least:

```text
SECRET_KEY=<long-random-secret>
GEMINI_API_KEY=<provider-key>
FRONTEND_URL=https://your-frontend-domain.example
VITE_API_URL=https://your-api-domain.example/api/v1
SECURE_COOKIES=true
POSTGRES_PASSWORD=<strong-database-password>
```

Never commit `.env` or real credentials.

## Local production-like run

The runtime-only build (`INSTALL_AI_DEPS=false`) installs the web, database, document-processing, and Gemini SDK packages but cannot perform local embedding or Chroma retrieval.

For the full AI runtime, set this before building:

```text
INSTALL_AI_DEPS=true
```

The full build downloads CPU PyTorch and can take a long time.

The current default Gemini model is `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` only to a model available to the configured Gemini account. `GEMINI_API_KEY` is required for answer generation; local embeddings and semantic retrieval do not require Gemini credentials.

From the repository root:

```powershell
docker compose up --build -d
docker compose ps
```

Verify:

- Frontend: `http://localhost:5173`
- API liveness: `http://localhost:8000/health/live`
- API readiness: `http://localhost:8000/health/ready`
- OpenAPI: `http://localhost:8000/docs`

Stop the stack:

```powershell
docker compose down
```

Volumes are retained by default. Use a deliberate volume-removal procedure only when data loss is intended.

## Production deployment checklist

1. Use a managed PostgreSQL instance or a backed-up PostgreSQL deployment.
2. Use HTTPS and set `SECURE_COOKIES=true`.
3. Set a strong unique `SECRET_KEY`.
4. Restrict `FRONTEND_URL` to the deployed frontend origin.
5. Store `GEMINI_API_KEY` in the platform secret manager.
6. Back up PostgreSQL, uploaded-file storage, and the Chroma volume.
7. Replace the process-local rate limiter with Redis-backed limiting for multiple backend instances.
8. Move ingestion and research jobs to durable workers before high-volume use.
9. Monitor `/health/live`, `/health/ready`, application logs, database capacity, and AI usage.
10. Run the CI workflow before deploying.

## Persistence, backup and restore

The source-of-truth and recovery responsibilities are separated as follows:

- `postgres_data`: users, metadata, conversations, processing records and citations. Back up PostgreSQL with `pg_dump` or the managed-provider equivalent.
- `storage_data`: original uploaded files. Back up the mounted storage volume or copy its contents to durable object storage.
- `chroma_data`: local embedding index. Back it up with the document storage and PostgreSQL snapshot; restore it together with matching document records, or re-index documents after a controlled restore.
- `redis_data`: local Redis state. It is not the source of truth for documents. Rebuildable Redis state may be restored or discarded according to the deployment’s queue/cache policy.

Example backup commands (run against an isolated backup destination and replace placeholders with deployment-specific values; do not run them against the repository workspace):

```powershell
docker compose exec -T postgres pg_dump -U <postgres-user> -d <database-name> > <backup-directory>\documind.sql
docker run --rm -v documind_storage_data:/source -v <backup-directory>:/backup alpine tar czf /backup/storage.tar.gz -C /source .
docker run --rm -v documind_chroma_data:/source -v <backup-directory>:/backup alpine tar czf /backup/chroma.tar.gz -C /source .
```

Restore PostgreSQL into a separately verified target first, restore the storage and Chroma volumes before starting the backend, then run `docker compose up -d` and verify `/health/ready`, document counts and a semantic query. Do not overwrite an existing production volume without an approved recovery procedure.

## Phase 5 release boundary

The local stack is suitable for a portfolio demonstration. Public production additionally requires a strong mandatory secret, HTTPS, private database/Redis networking, Redis-backed rate limiting, malware/archive scanning, isolated backup-restore testing and a manual screen-reader pass.

## CI

GitHub Actions is configured in `.github/workflows/ci.yml` to run backend Ruff/Pytest checks and frontend TypeScript/build checks on pushes and pull requests to `main`.

## Current validation boundary

The AI-enabled image has been built and run locally. Imports, MiniLM embedding generation, Chroma persistence, semantic search, vector cleanup on document deletion, and the Gemini RAG path were validated with synthetic data. External Gemini generation remains dependent on the configured account, model availability, quota, and network access.
