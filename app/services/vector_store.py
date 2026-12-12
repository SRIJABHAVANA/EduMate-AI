from functools import lru_cache

from langchain_core.documents import Document as LCDocument

from app.core.config import get_settings


@lru_cache(maxsize=1)
def _embedding_model():
    from langchain_community.embeddings import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name=get_settings().embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def _collection(user_id: int):
    from langchain_chroma import Chroma

    settings = get_settings()
    return Chroma(
        collection_name=f"edumate_user_{user_id}",
        embedding_function=_embedding_model(),
        persist_directory=str(settings.storage_dir / "chroma"),
    )


def add_chunks(user_id: int, document_id: int, chunks: list[LCDocument]) -> None:
    if not chunks:
        raise ValueError("The PDF contains no extractable text to index")
    for chunk in chunks:
        chunk.metadata["document_id"] = document_id
    _collection(user_id).add_documents(chunks)


def search_chunks(
    user_id: int,
    query: str,
    document_ids: list[int] | None = None,
    k: int | None = None,
) -> list[LCDocument]:
    from app.core.config import get_settings

    store = _collection(user_id)
    filter_by_document = None
    if document_ids:
        filter_by_document = {"document_id": {"$in": document_ids}}
    return store.similarity_search(
        query,
        k=k or get_settings().retrieval_k,
        filter=filter_by_document,
    )


def load_document_chunks(user_id: int, document_ids: list[int]) -> list[LCDocument]:
    if not document_ids:
        return []
    where = {"document_id": document_ids[0]} if len(document_ids) == 1 else {
        "document_id": {"$in": document_ids}
    }
    results = _collection(user_id).get(where=where, include=["documents", "metadatas"])
    documents = [
        LCDocument(page_content=text, metadata=metadata or {})
        for text, metadata in zip(results["documents"] or [], results["metadatas"] or [])
    ]
    return sorted(
        documents,
        key=lambda document: (
            int(document.metadata.get("document_id", 0)),
            int(document.metadata.get("page", 0)),
            int(document.metadata.get("start_index", 0)),
        ),
    )


def delete_document_chunks(user_id: int, document_id: int) -> None:
    _collection(user_id).delete(where={"document_id": document_id})
