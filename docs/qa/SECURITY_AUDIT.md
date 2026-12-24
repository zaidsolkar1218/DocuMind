# Security Audit

## Authentication

- Passwords are hashed with `pwdlib` Argon2; API responses expose no password hash.
- Access tokens are signed JWTs with type and expiry validation.
- Refresh tokens are random, stored hashed, revoked on rotation/logout, and delivered through an HttpOnly cookie.
- Invalid and missing bearer tokens were rejected with 401.

## Authorization

- Document and collection queries include the authenticated user ID.
- Live cross-user document read and delete attempts returned 404.
- No IDOR was observed in the tested document paths.

## File uploads

- Supported extensions are allowlisted.
- Empty files, oversized files, and basic signatures for PDF/office/image formats are checked.
- `Path(filename).name` removes path components and storage filenames are generated UUIDs.
- Recommendations: add content-type-independent deep file validation, malware scanning, archive-bomb limits, and asynchronous quarantine before processing.

## API and transport

- CORS is limited to `FRONTEND_URL`; credentials are enabled for refresh cookies.
- Local rate limiting exists, but it is process-local and should be Redis-backed in multi-instance production.
- Error responses use structured application errors; the fixed embedding path now returns 503 rather than leaking a traceback.
- Gemini SDK/provider failures are normalized to a generic 503 message without exposing API credentials or raw provider details.
- RAG prompts explicitly treat uploaded text as untrusted evidence and instruct the model to ignore embedded instructions.
- Local HTTP uses `SECURE_COOKIES=false`; production must use HTTPS and `SECURE_COOKIES=true`.

## Secrets and configuration

- Compose requires `SECRET_KEY` from the environment.
- AI credentials were not printed or included in reports.
- `core/config.py` contains a development fallback secret. This is a production-hardening finding: make the key mandatory and reject weak values at startup.

## Database and storage

- SQLAlchemy parameterized queries and foreign keys are used.
- User-owned storage paths use generated filenames.
- PostgreSQL and Redis are exposed on host ports in local Compose; production should restrict network exposure and credentials.

## Findings

1. **MEDIUM:** hardcoded development secret fallback; remove for production.
2. **MEDIUM:** local in-memory rate limiter does not coordinate across replicas.
3. **MEDIUM:** upload validation lacks malware/decompression-bomb scanning.
4. **LOW:** browser security regression suite is absent from this environment.

## Phase 5 update

Automated browser accessibility scans passed on dashboard, library and chat. Phase 5 added real corrupt/empty/unsupported upload assertions, valid PDF/DOCX browser lifecycle coverage, and confirmed the multi-page PDF indexing defect was a database-integrity issue rather than an authorization bypass.

Public-production blockers remain: remove/reject the development secret fallback, use Redis-backed rate limiting for multiple replicas, add malware/archive-bomb scanning, and keep PostgreSQL/Redis off public host interfaces. Manual screen-reader testing was unavailable and is not claimed as complete.

