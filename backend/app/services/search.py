from app.core.errors import AppError
from app.embeddings.provider import get_embedding_provider
from app.schemas.search import SearchResult
from app.vector_store.chroma import ChromaVectorStore


def semantic_search(user_id: str, query: str, top_k: int, document_ids: list[str] | None = None) -> list[SearchResult]:
    provider = get_embedding_provider()
    try:
        vector = provider.embed([query])[0]
    except RuntimeError as error:
        raise AppError(503, "embedding_unavailable", str(error)) from error
    where: dict[str, object] = {"user_id": user_id}
    if document_ids:
        where = {"$and": [{"user_id": user_id}, {"document_id": {"$in": document_ids}}]}
    try:
        response = ChromaVectorStore().query(vector, top_k, where)
    except RuntimeError as error:
        raise AppError(503, "vector_search_unavailable", str(error)) from error
    documents = response.get("documents", [[]])[0]
    metadatas = response.get("metadatas", [[]])[0]
    distances = response.get("distances", [[]])[0]
    results = []
    for text, metadata, distance in zip(documents, metadatas, distances, strict=False):
        results.append(SearchResult(chunk_id=str(metadata.get("chunk_id", "")), document_id=str(metadata.get("document_id", "")), document_name=str(metadata.get("document_name", "")), text=text, score=max(0.0, 1.0 - float(distance)), page_number=int(metadata["page_number"]) if metadata.get("page_number") else None, section_title=str(metadata["section_title"]) if metadata.get("section_title") else None))
    return results

