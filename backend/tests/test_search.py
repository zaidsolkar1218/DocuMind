from app.core.errors import AppError
from app.schemas.search import SearchResult
from app.services import search as search_service


class FakeProvider:
    model_name = "test-embedding-v1"
    dimension = 3

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0, 0.0] for _ in texts]


class FakeVectorStore:
    received_where: dict[str, object] | None = None

    def query(self, embedding: list[float], top_k: int, where: dict[str, object]) -> dict[str, object]:
        self.received_where = where
        assert embedding == [1.0, 0.0, 0.0]
        assert top_k == 3
        return {
            "documents": [["Evidence from the report."]],
            "metadatas": [[{"chunk_id": "chunk-1", "document_id": "doc-1", "document_name": "report.pdf", "page_number": 2, "section_title": "Findings"}]],
            "distances": [[0.1]],
        }


def test_semantic_search_applies_user_and_document_filters(monkeypatch) -> None:
    store = FakeVectorStore()
    monkeypatch.setattr(search_service, "get_embedding_provider", lambda: FakeProvider())
    monkeypatch.setattr(search_service, "ChromaVectorStore", lambda: store)

    results = search_service.semantic_search("user-1", "What did the report find?", 3, ["doc-1"])

    assert results == [SearchResult(chunk_id="chunk-1", document_id="doc-1", document_name="report.pdf", text="Evidence from the report.", score=0.9, page_number=2, section_title="Findings")]
    assert store.received_where == {"$and": [{"user_id": "user-1"}, {"document_id": {"$in": ["doc-1"]}}]}


def test_semantic_search_reports_missing_embedding_runtime(monkeypatch) -> None:
    class MissingProvider:
        def embed(self, texts: list[str]) -> list[list[float]]:
            raise RuntimeError("Sentence Transformers is not installed.")

    monkeypatch.setattr(search_service, "get_embedding_provider", lambda: MissingProvider())

    try:
        search_service.semantic_search("user-1", "query", 3)
    except AppError as error:
        assert error.status_code == 503
        assert error.code == "embedding_unavailable"
    else:
        raise AssertionError("semantic_search should report unavailable embeddings")


def test_semantic_search_reports_vector_store_failure(monkeypatch) -> None:
    class WorkingProvider:
        def embed(self, texts: list[str]) -> list[list[float]]:
            return [[1.0, 0.0, 0.0] for _ in texts]

    class FailingVectorStore:
        def query(self, embedding: list[float], top_k: int, where: dict[str, object]) -> dict[str, object]:
            raise RuntimeError("synthetic Chroma failure")

    monkeypatch.setattr(search_service, "get_embedding_provider", lambda: WorkingProvider())
    monkeypatch.setattr(search_service, "ChromaVectorStore", lambda: FailingVectorStore())

    try:
        search_service.semantic_search("user-1", "query", 3)
    except AppError as error:
        assert error.status_code == 503
        assert error.code == "vector_search_unavailable"
    else:
        raise AssertionError("semantic_search should report vector-store failure")
