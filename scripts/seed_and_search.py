from nonprofit_search.infrai_gateway import InfraiGateway
from nonprofit_search.models import Audience, ContentKind, ContentRecord, SearchRequest
from nonprofit_search.search_service import NonprofitSearch


records = [
    ContentRecord(
        id="receipt-1042",
        title="January donation receipt",
        body="Your January gift of $75 funded twelve pantry deliveries.",
        kind=ContentKind.DONOR_RECEIPT,
        audience=Audience.DONOR,
    ),
    ContentRecord(
        id="volunteer-saturday",
        title="Saturday shift reminder",
        body="The food sorting shift starts Saturday at 9 AM. Enter through the loading door.",
        kind=ContentKind.VOLUNTEER_REMINDER,
        audience=Audience.VOLUNTEER,
    ),
    ContentRecord(
        id="campaign-spring",
        title="Spring campaign report",
        body="The spring appeal reached 82 percent of its household participation target.",
        kind=ContentKind.CAMPAIGN_REPORT,
        audience=Audience.STAFF,
    ),
]


def main() -> None:
    search = NonprofitSearch(InfraiGateway())
    print(search.index(records).model_dump_json(indent=2))
    result = search.search(
        SearchRequest(query="When does my sorting shift begin?", audience=Audience.VOLUNTEER)
    )
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()

