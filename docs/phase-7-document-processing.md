# Phase 7 Document Processing

Phase 7 adds the multi-format document ingestion engine.

## Implemented

- Format-specific extraction adapters for PDF, DOCX, PPTX, TXT, CSV, XLSX and images.
- PDF page-preserving extraction with OCR fallback attempts for sparse pages.
- DOCX paragraph and table extraction.
- PPTX slide and table extraction.
- CSV/XLSX sheet and row-oriented text extraction.
- Image OCR adapter with explicit warnings when Tesseract is unavailable.
- Text normalization and encoding fallback for text files.
- Processing status transitions: `uploaded` → `processing` → `completed` or `failed`.
- Page/slide/sheet/document unit persistence.
- Extracted text size, unit count, page count, processing duration and warnings.
- Background ingestion after upload.
- Manual retry endpoint: `POST /api/v1/documents/{document_id}/process`.
- Real adapter tests for TXT, CSV and PDF.

## Processing boundary

Chunking, embeddings and vector indexing are intentionally deferred to Phase 8. The extracted units are stored with their source locations so later chunking can preserve citations.

## OCR limitation

`pytesseract` is installed as a Python adapter, but the Tesseract executable is not currently installed on the machine. Scanned pages and images therefore receive a visible processing warning instead of being silently treated as successfully extracted.

