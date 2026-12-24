# Phase 6 Document Management

Phase 6 adds the secure document and collection management boundary.

## Implemented

- Authenticated multipart uploads.
- Extension, size, empty-file and basic signature validation.
- Per-user SHA-256 duplicate detection.
- Local filesystem storage behind a storage abstraction.
- Safe generated storage names and path containment checks.
- Document list, detail and status endpoints.
- Document rename endpoint.
- Document deletion with stored-file cleanup.
- Collection create, list, update and delete endpoints.
- Queued ingestion job records.
- Frontend upload control and live document-library listing.
- Cross-user document isolation tests.

## API endpoints

- `POST /api/v1/documents/upload`
- `GET /api/v1/documents`
- `GET /api/v1/documents/{document_id}`
- `GET /api/v1/documents/{document_id}/status`
- `PATCH /api/v1/documents/{document_id}?filename=...`
- `DELETE /api/v1/documents/{document_id}`
- `POST /api/v1/collections`
- `GET /api/v1/collections`
- `PATCH /api/v1/collections/{collection_id}`
- `DELETE /api/v1/collections/{collection_id}`

## Deliberate boundary

Files are stored and marked `uploaded`, with an ingestion job recorded as `queued`. Text extraction, OCR, chunking and processing completion are Phase 7 responsibilities. The application does not claim a file is processed before those services exist.

