import os
import time
from collections.abc import Callable
from typing import Any

import httpx
from openai import OpenAI


BASE_URL = "https://api.infrai.cc/v1"


class InfraiError(Exception):
    def __init__(self, code: str, detail: dict[str, Any], status_code: int) -> None:
        super().__init__(detail.get("message") or code)
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiGateway:
    def __init__(
        self,
        api_key: str | None = None,
        http_client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        key = api_key or os.environ["INFRAI_API_KEY"]
        self._ai = OpenAI(api_key=key, base_url="https://api.infrai.cc/v1")
        self._http = http_client or httpx.Client(
            base_url=BASE_URL,
            headers={"Authorization": f"Bearer {key}"},
            timeout=30.0,
        )
        self._sleep = sleep

    def embed(self, texts: list[str]) -> list[list[float]]:
        response = self._ai.embeddings.create(model="auto", input=texts)
        return [item.embedding for item in response.data]

    def create_collection(self, collection: str, dimension: int) -> dict[str, Any]:
        return self._request(
            "POST",
            "/vector/collection/create",
            {"collection": collection, "dimension": dimension, "metric": "cosine", "metadata": {"domain": "nonprofit_content"}},
            idempotency_key=f"create-{collection}-{dimension}",
        )

    def upsert(self, collection: str, vectors: list[dict[str, Any]]) -> dict[str, Any]:
        stable_ids = "-".join(sorted(vector["id"] for vector in vectors))
        return self._request(
            "POST",
            "/vector/upsert",
            {"collection": collection, "vectors": vectors},
            idempotency_key=f"upsert-{collection}-{stable_ids}",
        )

    def query(
        self, collection: str, embedding: list[float], top_k: int, audience: str
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/vector/query",
            {
                "collection": collection,
                "embedding": embedding,
                "top_k": top_k,
                "filter": {"audience": audience},
                "include_metadata": True,
            },
        )

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        for attempt in range(4):
            response = self._http.request(method=method, url=path, json=payload, headers=headers)
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise RuntimeError("Infrai returned a non-JSON response")

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else float(2**attempt)
                    self._sleep(delay)
                    continue
                raise InfraiError(error.get("code", "INFRAI_ERROR"), error, response.status_code)

            if response.status_code >= 500:
                response.raise_for_status()
            return envelope.get("data") or {}

        raise AssertionError("retry loop exhausted")

