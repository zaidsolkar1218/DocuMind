# Phase 11 — Advanced Document Intelligence

## Implemented

- Hierarchical-style summary workflow with configurable summary type and length.
- Structured information extraction using user-defined field schemas.
- Pydantic validation of extraction output and missing-field normalization to `null`.
- Multi-document comparison with similarities, differences, contradictions, citations, and deterministic numeric snapshots.
- Persisted extraction results in `extracted_information`.
- JSON, CSV, and XLSX exports for persisted extraction results.
- Export ownership checks and authenticated downloads.
- Connected analysis workspace for summaries, extraction, comparison, citations, and exports.

## API endpoints

- `POST /api/v1/documents/{document_id}/summarize`
- `POST /api/v1/documents/{document_id}/extract`
- `POST /api/v1/comparison/create`
- `POST /api/v1/exports/create`
- `GET /api/v1/exports/{export_id}`
- `GET /api/v1/exports/{export_id}/download`

## Grounding and validation

All analysis starts from authenticated user-owned `document_chunks`. Model citation IDs are checked against those rows, invalid citations are removed, and non-exact excerpts fall back to stored source text. Numeric comparisons use a deterministic Python extraction pass so the model is not trusted for arithmetic or value transcription.

## Known limitations

- Summaries and comparisons require indexed chunks and a configured Gemini provider.
- Extraction schemas currently use field descriptions rather than arbitrary generated Pydantic classes.
- Export jobs are generated synchronously; a worker queue can be introduced when files become large.
- The current interface focuses on one primary document for summarization/extraction and up to five documents for comparison.
