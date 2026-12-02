# External APIs

**N9: nothing in this file may be written from memory.** No model ID, no quota, no price,
no field list is recorded here until it has been read off the live documentation, and every
entry carries the date it was checked. An entry with `Date checked: —` is **unverified and
must not be coded against**.

Phase 0 creates this file as the verification checklist. The rows are filled as each
feature needs them: F3 for Vertex, F8/F9 for the lane sources, F10 for the connectors.
Where a column is empty below, that is the honest state, not an omission.

## How to fill a section

1. Open the provider's live reference page.
2. Record: the exact endpoint, the fields we read, the rate limit, the quota, the unit
   price, the auth mechanism, and the geographic coverage.
3. Record the **date checked** and the page URL.
4. If a value cannot be found on the page, write `unknown — asked <who> on <date>`. Never
   a plausible number.

---

## Vertex AI — generation, vision, embeddings (F3)

| Field | Value |
|---|---|
| Date checked | — |
| Generation model ID | — (config: `VERTEX_GENERATION_MODEL_ID`) |
| Vision model ID | — (config: `VERTEX_VISION_MODEL_ID`) |
| Embedding model ID | — (config: `VERTEX_EMBEDDING_MODEL_ID`) |
| Region | — (config: `VERTEX_LOCATION`) |
| Structured output mechanism | — |
| Input / output price per 1M tokens | — |
| Rate limit / quota | — |

**To verify:** list the model catalog available to *our* project and region — the catalog
differs by region and by project. Record what the call returned, with the date. Do not
copy a model ID out of a blog post, out of BOOTSTRAP.md, or out of a model's own training
memory. `llm/client.py` reads these from config and must fail loudly when they are unset.

## Meta Ad Library API (F9 competitor lane, F10 connector)

| Field | Value |
|---|---|
| Date checked | — |
| Endpoint | — |
| Fields we read | — |
| Auth | app token; ID verification required before access |
| Rate limit | — |
| Cost | — |
| Coverage | **Commercial ads: EU/UK only.** Confirm current scope at verification time. |

**Access is a lead-time blocker** — ID verification has historically taken around two
weeks. Start it before F9.

## Google Ads Transparency Center — BigQuery dataset (F9 competitor lane)

| Field | Value |
|---|---|
| Date checked | — |
| Dataset / table | — |
| Fields we read | — |
| Query cost model | BigQuery on-demand bytes-scanned — record the current rate |
| Coverage | **EEA + Turkey.** Confirm at verification time. |

## YouTube Data API (F9 audience + creator lanes)

| Field | Value |
|---|---|
| Date checked | — |
| Endpoints | `commentThreads` (audience), `videos` / `search` (creator) — confirm |
| Fields we read | — |
| Auth | API key (`SECRET_NAME_YOUTUBE_API_KEY`) |
| Quota | **unit-costed per endpoint; record the per-call unit cost and the daily quota** |

The quota is the binding constraint on the audience lane's budget. The lane budget in
`docs/agents.md` is provisional until this row is filled.

## Instagram Graph API — `business_discovery` (F9 creator lane)

| Field | Value |
|---|---|
| Date checked | — |
| Endpoint | — |
| Fields we read | — |
| Auth | long-lived token + an IG professional account we control |
| Rate limit | — |
| Constraints | discovery is limited to professional accounts; record the exact limits |

## Reddit API (F9 audience lane)

| Field | Value |
|---|---|
| Date checked | — |
| Endpoints | — |
| Auth | OAuth app (`SECRET_NAME_REDDIT_CLIENT_SECRET`) |
| Rate limit | — |
| Cost | — |
| Terms | record the current stance on commercial use before the lane ships |

## BigQuery Google Trends (F9 trend lane)

| Field | Value |
|---|---|
| Date checked | — |
| Dataset / table | — |
| Geography granularity for IN | — |
| Query cost | — |

## Weather + calendar (F9 context lane)

| Field | Value |
|---|---|
| Date checked | — |
| Provider | not chosen |
| Endpoint | — |
| Cost | — |

Pick the provider in an ADR before implementing; the lane's value is low and its budget is
two calls, so a free source with a clear licence beats a good one with an unclear one.

---

## India competitor-ad sourcing — OPEN

The free official sources do not cover India. Covering it means a paid scraper and a
terms-of-service decision. **Do not build the competitor lane's India path until this is
decided.** The lane ships with the EU/UK and YouTube paths, and the India adapter is a
declared gap. See BOOTSTRAP §10 and `docs/decisions/` once decided.
