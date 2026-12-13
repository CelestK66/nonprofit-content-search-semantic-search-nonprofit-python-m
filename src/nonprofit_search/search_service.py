from typing import Any

from .models import ContentRecord, IndexResult, SearchHit, SearchRequest, SearchResult


COLLECTION = "nonprofit-content"


class NonprofitSearch:
    def __init__(self, gateway: Any) -> None:
        self._gateway = gateway

    def index(self, records: list[ContentRecord]) -> IndexResult:
        embeddings = self._gateway.embed([record.body for record in records])
        self._gateway.create_collection(COLLECTION, len(embeddings[0]))
        vectors = [
            {
                "id": record.id,
                "embedding": embedding,
                "metadata": {
                    "title": record.title,
                    "body": record.body,
                    "kind": record.kind.value,
                    "audience": record.audience.value,
                },
            }
            for record, embedding in zip(records, embeddings, strict=True)
        ]
        self._gateway.upsert(COLLECTION, vectors)
        return IndexResult(indexed=len(vectors))

    def search(self, request: SearchRequest) -> SearchResult:
        embedding = self._gateway.embed([request.query])[0]
        result = self._gateway.query(
            COLLECTION, embedding, request.top_k, request.audience.value
        )
        hits = []
        for item in result.get("items", []):
            metadata = item["metadata"]
            hits.append(
                SearchHit(
                    id=item["id"],
                    score=item["score"],
                    title=metadata["title"],
                    body=metadata["body"],
                    kind=metadata["kind"],
                    audience=metadata["audience"],
                )
            )
        return SearchResult(hits=hits)
