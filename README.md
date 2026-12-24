# DocuMind AI

DocuMind AI is an AI-powered document intelligence and research platform built with React, FastAPI, PostgreSQL, ChromaDB and Google Gemini.

## Current status

Phase 15 deployment and release configuration is in place. The repository now includes backend/frontend Dockerfiles, production Compose services, health checks, persistent volumes, GitHub Actions CI, deployment documentation, and validated application builds.

Python 3.12 or 3.13 remains preferred for the later document-processing and ML dependencies. The current foundation also runs on the installed Python 3.14 interpreter.

The AI-enabled Docker image installs CPU PyTorch, Sentence Transformers, ChromaDB, and LangGraph when `INSTALL_AI_DEPS=true`. Embeddings use `sentence-transformers/all-MiniLM-L6-v2` and vectors persist in the `chroma_data` volume. Gemini generation requires `GEMINI_API_KEY` and the configured model.

## Development commands

### Backend

~~~powershell
cd backend
uv venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -r requirements-dev.txt
uv run --python .venv/Scripts/python.exe uvicorn app.main:app --reload --port 8000
~~~

### Frontend

~~~powershell
cd frontend
npm install
npm run dev
~~~

### Infrastructure

~~~powershell
docker compose up -d
~~~

Docker is required for the infrastructure command.

Docker uses the AI-enabled image when `INSTALL_AI_DEPS=true` is set in `.env`. The first build downloads CPU PyTorch and the local embedding/vector dependencies and can take several minutes.

The authenticated dashboard uses live, account-scoped metrics. The document library supports filename search, format/status filters, sorting, pagination, details, download and confirmed deletion. Build the AI image with `INSTALL_AI_DEPS=true`; set `GEMINI_API_KEY` only when Gemini answer generation is required. Local embeddings and ChromaDB indexing are independent of Gemini generation.

### Production-like deployment

See [docs/deployment.md](docs/deployment.md) for environment configuration, Compose commands, health checks, backups, and production safeguards.

## Environment

Copy `.env.example` to `.env` and set values locally. Never commit `.env` or real API keys.

## Testing

```powershell
cd backend
python -m pytest -q
python -m ruff check app tests

cd ..\frontend
npm run lint
npm run build
.\node_modules\.bin\playwright.cmd test
```

The browser suite covers authentication, protected routes, responsive layouts, document actions, accessibility scans, grounded chat, and real PDF/DOCX lifecycles. Synthetic test accounts and fixtures are used; external Gemini generation remains dependent on the configured provider account and network.

## Security and known limitations

DocuMind uses Argon2 password hashing, signed expiring access tokens, hashed refresh tokens, ownership-scoped document queries, allowlisted uploads and structured provider errors. For public deployment, use HTTPS, a strong mandatory `SECRET_KEY`, private PostgreSQL/Redis networking, Redis-backed rate limiting, malware/archive scanning and tested backups. Manual screen-reader testing was not available during the local QA audit.

