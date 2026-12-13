from enum import StrEnum
import json
from typing import get_args, get_origin, get_type_hints

try:
    from pydantic import BaseModel, Field
except ModuleNotFoundError:  # Keep direct, dependency-free domain imports usable.
    class BaseModel:
        def __init__(self, **values):
            for name, annotation in get_type_hints(self.__class__).items():
                if name in values:
                    value = values[name]
                    if isinstance(annotation, type) and issubclass(annotation, StrEnum):
                        value = annotation(value)
                    elif get_origin(annotation) is list:
                        item_type = get_args(annotation)[0]
                        if isinstance(item_type, type) and issubclass(item_type, BaseModel):
                            value = [item_type(**item) if isinstance(item, dict) else item for item in value]
                    setattr(self, name, value)

        def model_dump_json(self, **kwargs):
            return json.dumps(self.__dict__, default=str, **kwargs)

    def Field(default=None, **_constraints):
        return default


class Audience(StrEnum):
    DONOR = "donor"
    VOLUNTEER = "volunteer"
    STAFF = "staff"


class ContentKind(StrEnum):
    DONOR_RECEIPT = "donor_receipt"
    VOLUNTEER_REMINDER = "volunteer_reminder"
    CAMPAIGN_REPORT = "campaign_report"


class ContentRecord(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    body: str = Field(min_length=1)
    kind: ContentKind
    audience: Audience


class IndexRequest(BaseModel):
    records: list[ContentRecord] = Field(min_length=1)


class IndexResult(BaseModel):
    indexed: int


class SearchRequest(BaseModel):
    query: str = Field(min_length=2)
    audience: Audience
    top_k: int = Field(default=5, ge=1, le=20)


class SearchHit(BaseModel):
    id: str
    score: float
    title: str
    body: str
    kind: ContentKind
    audience: Audience


class SearchResult(BaseModel):
    hits: list[SearchHit]
