# Phase 13 — Evaluation and Security

## Implemented

- Offline evaluation metric library:
  - Precision@K.
  - Recall@K.
  - Mean Reciprocal Rank.
  - Citation accuracy.
  - Unsupported claim rate.
- Dataset runner under `backend/app/evaluation/runner.py`.
- Empty `dataset.json` template to be populated with manually reviewed document/question cases.
- Authorization tests for document, conversation, and research-resource isolation.
- Prompt-injection handling tests confirming source text is treated as untrusted evidence.
- Upload validation tests for supported extensions, signatures, empty files, and size limits.
- In-memory API rate limiting middleware with `429` and `Retry-After` responses.

## Honest evaluation policy

The repository does not claim retrieval or generation quality from synthetic results. The metric runner returns zero-case output until a reviewed dataset is supplied. Once the dataset is populated, retrieval IDs can be passed to `evaluate_retrieval` and results can be recorded for each configuration.

## Security controls reviewed

- Argon2 password hashing.
- JWT access tokens and HTTP-only refresh cookies.
- User ownership predicates on documents, chunks, conversations, research reports, and exports.
- Safe filename normalization and local-storage path containment.
- File extension, signature, size, and empty-file validation.
- Prompt-injection instructions explicitly excluded from document authority.
- Citation validation against stored owned chunks.
- CORS restricted to the configured frontend origin.
- API rate limiting for local/development deployments.

## Known limitations

- The in-memory limiter is process-local. Production deployment should replace it with Redis-backed distributed rate limiting.
- The evaluation dataset is a template and requires manual curation from representative documents.
- Dependency and model availability still affect live AI evaluation; automated tests mock external model/vector calls.
