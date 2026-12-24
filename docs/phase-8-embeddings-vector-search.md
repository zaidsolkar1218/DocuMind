# Phase 8 — Embeddings and Vector Search

## Scope

Phase 8 establishes the semantic-search infrastructure. It does not implement grounded answer generation, chat orchestration, reranking, or hybrid retrieval; those belong to Phase 9 and later.

## Implemented design

1. `EmbeddingProvider` defines the provider boundary.
2. `SentenceTransformerProvider` lazily loads the configured Hugging Face model and generates normalized, batched vectors.
3. `chunk_text` creates overlapping text chunks while retaining source offsets.
4. `ChromaVectorStore` owns ChromaDB collection access, upsert, query, and document cleanup.
5. `index_document_by_id` converts extracted document units into relational `document_chunks` rows and Chroma records.
6. `POST /api/v1/search/semantic` performs user-scoped semantic retrieval with optional document filters.
7. Document deletion removes the associated Chroma records when the vector runtime is available.

## Metadata and isolation

Every vector record stores `user_id`, `document_id`, `document_name`, `chunk_id`, unit information, page number, and section title. Search always filters on the authenticated user's ID. Optional document filters are combined with that ownership filter.

Relational chunks store the embedding model name and dimension. This prevents silently mixing incompatible models in later migrations or re-indexing jobs.

## Configuration

- `EMBEDDING_MODEL`: default `sentence-transformers/all-MiniLM-L6-v2`
- `EMBEDDING_BATCH_SIZE`: default `32`
- `CHROMA_PERSIST_DIRECTORY`: default `./.chroma`
- `CHROMA_COLLECTION_NAME`: default `documind_chunks`

## Verification

The test suite validates chunk boundaries, overlap, empty input, deterministic provider substitution, search scoring, and ownership/document filters without requiring model downloads or a running Chroma service.

The actual ML runtime was not executed in this environment: installing the dependencies attempted to download a large PyTorch wheel and failed with a Windows file-lock/timeout error. Before production use, install the requirements in a supported Python 3.12/3.13 environment and run an integration test that creates vectors and queries the persistent collection.

## Next phase

Phase 9 can build query processing, context assembly, Gemini generation, citation validation, and retrieval evaluation on top of this boundary.
