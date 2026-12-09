from __future__ import annotations

import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from src.config import (
    CHROMA_HOST, CHROMA_PORT,
    EMBEDDING_MODEL, HISTORICAL_COLLECTION, RESOLVED_COLLECTION,
)

_embeddings: HuggingFaceEmbeddings | None = None
_chroma_client: chromadb.HttpClient | None = None


def get_embeddings() -> HuggingFaceEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings


def get_chroma_client() -> chromadb.HttpClient:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.HttpClient(
            host=CHROMA_HOST,
            port=CHROMA_PORT,
            settings=Settings(anonymized_telemetry=False),
        )
    return _chroma_client


def get_historical_store() -> Chroma:
    return Chroma(
        client=get_chroma_client(),
        collection_name=HISTORICAL_COLLECTION,
        embedding_function=get_embeddings(),
    )


def get_resolved_store() -> Chroma:
    return Chroma(
        client=get_chroma_client(),
        collection_name=RESOLVED_COLLECTION,
        embedding_function=get_embeddings(),
    )


def search_tickets(
    query: str,
    collection: str = HISTORICAL_COLLECTION,
    k: int = 5,
    filter_meta: dict | None = None,
) -> list[dict]:
    store = get_historical_store() if collection == HISTORICAL_COLLECTION else get_resolved_store()
    results = store.similarity_search_with_relevance_scores(
        query, k=k, filter=filter_meta
    )
    output = []
    for doc, score in results:
        entry = {"score": round(score, 4), **doc.metadata}
        entry["text"] = doc.page_content
        output.append(entry)
    return output


def add_resolved_case(case: dict) -> None:
    store = get_resolved_store()
    text = f"{case.get('subject', '')} {case.get('body', '')} {case.get('resolution', '')}"
    store.add_texts(
        texts=[text],
        metadatas=[{
            "ticket_id": str(case.get("ticket_id", "")),
            "customer_id": str(case.get("customer_id", "")),
            "queue": case.get("queue", ""),
            "type": case.get("type", ""),
            "priority": case.get("priority", ""),
            "tags": str(case.get("tags", "")),
            "resolution": case.get("resolution", ""),
            "confidence": str(case.get("confidence", "")),
        }],
        ids=[f"resolved_{case.get('ticket_id', '')}"],
    )
