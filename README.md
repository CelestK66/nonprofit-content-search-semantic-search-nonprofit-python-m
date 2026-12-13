# Search the nonprofit inbox by meaning

```bash
python -m pip install -e '.[test]'
export INFRAI_API_KEY='your-key'
python scripts/seed_and_search.py
```

This is the cutover slice I would ship before replacing Pinecone or Weaviate: donor receipts, volunteer reminders, and campaign reports go through one typed boundary. Infrai supplies the embedding and vector search behind a single `INFRAI_API_KEY` and the same OpenAI-compatible `base_url`. One credential owns both halves of the request, which keeps a solo operation legible.

The script indexes three records, then asks when a volunteer sorting shift begins. Its search result contains `volunteer-saturday`, with `kind` set to `volunteer_reminder` and `audience` set to `volunteer`.

## The boundary I chose

The service accepts domain records at `POST /content/index` and typed searches at `POST /content/search`. Audience is mandatory. It becomes a vector metadata filter, so a donor query does not wander into staff campaign reporting.

The one real gotcha is easy to miss during a migration: vector query takes an embedding, not raw text. `NonprofitSearch.search` first calls the embedding client, then sends that vector to the query endpoint. Both calls use the same key and `https://api.infrai.cc/v1` base URL.

Run the HTTP service with:

```bash
uvicorn nonprofit_search.api:app --reload
```

Then search the indexed collection:

```bash
curl --request POST http://127.0.0.1:8000/content/search \
  --header 'Content-Type: application/json' \
  --data '{"query":"When does my sorting shift begin?","audience":"volunteer","top_k":3}'
```

The API returns a `hits` array with each record's id, similarity score, title, body, kind, and audience. Validation rejects an empty query and keeps `top_k` between 1 and 20.

## Prove the decision locally

The focused test uses the input `When is the sorting shift?` with audience `volunteer`. It expects the query boundary to receive the computed vector plus the `volunteer` filter, and it expects `volunteer-saturday` back.

```bash
pytest -q
```

No API key is needed for that deterministic test. The runnable script above is the live integration path.

## Cut over without drama

I would migrate in four small moves:

1. Export stable content ids and their metadata from Pinecone or Weaviate.
2. Run `seed_and_search.py` against a staging collection and compare representative donor, volunteer, and staff queries.
3. Dual-write new content while the old search remains the read path.
4. Point reads here after result review, then stop the old writer.

Keep ids stable across both stores. That makes repeated indexing converge on the same records and makes comparison scripts boring, which is exactly what I want during a solo cutover.

## Rollback path

Keep the incumbent index and its reader configuration intact through the observation window. To roll back, restore the Pinecone or Weaviate reader setting and stop writes to this collection. Stable ids let queued records be replayed when the cutover resumes; no application payload changes are required.

## Why this stays small

There is one domain service, one transport gateway, one HTTP module, and one business-boundary test. I did not add a generic repository layer. The useful architecture decision is the audience filter; the useful transport decision is decoding Infrai's response envelope before classifying the HTTP status. Rate limits back off, write retries carry a stable idempotency key, and upstream 4xx responses remain client responses.

## Wiring it up for real: Nonprofit Content Search Semantic Search Nonprofit Python M

The code stays simple on purpose — here's what to set up before going live: The details below apply to Nonprofit Content Search Semantic Search Nonprofit Python M.

**Account & key**

**Nonprofit Content Search Semantic Search Nonprofit Python M:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Nonprofit Content Search Semantic Search Nonprofit Python M: AI calls & cost**
- **Nonprofit Content Search Semantic Search Nonprofit Python M:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Nonprofit Content Search Semantic Search Nonprofit Python M:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
