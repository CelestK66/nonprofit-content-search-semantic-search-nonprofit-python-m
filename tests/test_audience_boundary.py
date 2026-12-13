from nonprofit_search.models import Audience, SearchRequest
from nonprofit_search.search_service import COLLECTION, NonprofitSearch


class RecordingGateway:
    def __init__(self) -> None:
        self.query_call: tuple | None = None

    def embed(self, texts: list[str]) -> list[list[float]]:
        assert texts == ["When is the sorting shift?"]
        return [[0.2, 0.8]]

    def query(self, collection: str, embedding: list[float], top_k: int, audience: str) -> dict:
        self.query_call = (collection, embedding, top_k, audience)
        return {
            "items": [
                {
                    "id": "volunteer-saturday",
                    "score": 0.94,
                    "metadata": {
                        "title": "Saturday shift reminder",
                        "body": "The sorting shift starts Saturday at 9 AM.",
                        "kind": "volunteer_reminder",
                        "audience": "volunteer",
                    },
                }
            ]
        }


def test_volunteer_search_applies_audience_boundary() -> None:
    gateway = RecordingGateway()
    search = NonprofitSearch(gateway)

    result = search.search(
        SearchRequest(query="When is the sorting shift?", audience=Audience.VOLUNTEER, top_k=3)
    )

    assert gateway.query_call == (COLLECTION, [0.2, 0.8], 3, "volunteer")
    assert [hit.id for hit in result.hits] == ["volunteer-saturday"]
    assert result.hits[0].kind.value == "volunteer_reminder"

