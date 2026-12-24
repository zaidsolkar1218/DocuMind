from typing import Any

from app.core.config import get_settings


class ChromaVectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self._collection = None
        self._path = settings.chroma_persist_directory
        self._collection_name = settings.chroma_collection_name

    @property
    def collection(self):
        if self._collection is None:
            try:
                import chromadb
            except ImportError as error:
                raise RuntimeError("ChromaDB is not installed. Install the Phase 8 AI dependencies.") from error
            client = chromadb.PersistentClient(path=self._path)
            self._collection = client.get_or_create_collection(name=self._collection_name, metadata={"hnsw:space": "cosine"})
        return self._collection

    def upsert(self, ids: list[str], embeddings: list[list[float]], documents: list[str], metadatas: list[dict[str, Any]]) -> None:
        if ids:
            self.collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    def delete_document(self, document_id: str) -> None:
        self.collection.delete(where={"document_id": document_id})

    def query(self, embedding: list[float], top_k: int, where: dict[str, Any]) -> dict[str, Any]:
        return self.collection.query(query_embeddings=[embedding], n_results=top_k, where=where, include=["documents", "metadatas", "distances"])

