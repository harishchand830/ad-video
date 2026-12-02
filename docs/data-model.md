# Data model

**Status: proposed shape. The DDL lands in F1.** This file is the contract F1 implements;
F1 adds the migration files and this document becomes the record of what shipped.

Two things in here are deliberately *not* written yet, and must not be guessed:

- The **existing** tables (`brand_guides`, `amazon_products`, `brand_references`,
  `post_table`, `reference_frames`, `bg_masters`, `clippedVersions`, `joborders`) are
  listed below by name and purpose only. Their columns are not reproduced from memory.
  **BLOCKED:** needs read access to the dev Spanner instance (see BOOTSTRAP §10).
- Whether new tables go in the existing database or a new one. **BLOCKED:** decision.

## Conventions

- Keys are `STRING(36)` UUIDs unless stated.
- Timestamps are `TIMESTAMP` with `allow_commit_timestamp` where the row is append-only.
- Enums are stored as `STRING` and validated in `domain/enums.py`. A new value is a
  schema change, not a free-text write.
- Every brand-owned table has `brand_id STRING(36) NOT NULL` as the leading key column so
  it interleaves under `brands` and so tenancy is enforced by the key, not only by a filter.
- `ext_*` tables have **no `brand_id`** (N3) and are never interleaved under a brand table.

## Brand-owned tables

### `brands`
| Column | Type | Notes |
|---|---|---|
| `brand_id` | STRING(36) | PK |
| `name` | STRING(MAX) | |
| `market` | STRING(8) | ISO country, e.g. `IN` |
| `created_at` | TIMESTAMP | |
| `deleted_at` | TIMESTAMP | NULL until deletion; deletion cascades, see security.md |

### `products`
`(brand_id, product_id)` — interleaved in `brands`. Catalogue identity, category, and the
reference to catalogue imagery used for product-locked shots.

### `product_attributes`
`(brand_id, product_id, attribute_key)`. Each row carries `value`, `provenance`
(`observed | supplied | verified`), `source_ref`, `captured_at`.
**Invariant (N1):** a row with provenance `observed` or `supplied` can never be updated to
`verified` without a `source_ref` pointing at a spec sheet or filing. The gate is in code
(`gates/claim_gate.py`), not in a CHECK constraint, because the rule needs the source.

### `campaigns`
`(brand_id, campaign_id)`. Intent: objective, market, duration, placement, constraints,
`created_at`. The unit a research job and a cost ledger attribute to.

### `research_jobs`
`(brand_id, campaign_id, job_id)`. `status`, `lanes_planned`, `lanes_succeeded`,
`lanes_failed`, `budget_calls`, `calls_made`, `cost_micros`, `started_at`, `finished_at`.
Append-only status history in `research_job_events`.

### `evidence_items`
`(brand_id, campaign_id, evidence_id)`.

| Column | Type | Notes |
|---|---|---|
| `claim_type` | STRING(16) | `fact` \| `observation` \| `prior` \| `hypothesis` — never coerced (N2) |
| `statement` | STRING(MAX) | |
| `source_url` | STRING(MAX) | NULL only for `prior` rows sourced from `creative_priors` |
| `source_kind` | STRING(32) | `study` \| `platform_api` \| `observed_ad` \| `first_party` |
| `observed_at` | TIMESTAMP | when the underlying thing was true |
| `geography` | STRING(8) | |
| `sample_size` | INT64 | NULL where not applicable, never zero-as-unknown |
| `confidence` | FLOAT64 | |
| `decays_at` | TIMESTAMP | after this, the item is stale and marked in the pack |
| `limitations` | STRING(MAX) | NOT NULL. An item with no stated limits is not evidence |
| `lane` | STRING(32) | which lane produced it |

### `concepts`
`(brand_id, campaign_id, concept_id)`. `territory`, `duration_s`, `rank`,
`rubric_score`, `gate_results` (JSON), `hypothesis` (JSON: `we_believe` / `so_if` /
`then` / `wrong_if`), `embedding ARRAY<FLOAT64>` for MMR.

### `concept_beats`
`(brand_id, campaign_id, concept_id, beat_index)`. `role` (hook / demo / payoff / …),
`duration_s`, `shots` (JSON), each shot carrying `product_lock BOOL` and, when locked,
`catalogue_image_ref`. This is the table F12 reads when writing into `reference_frames`.

### `concept_evidence`
`(brand_id, campaign_id, concept_id, evidence_id)` — the traceability join. A rationale
that cannot be joined back to an `evidence_items` row does not ship.

### `concept_feedback`
`(brand_id, campaign_id, concept_id, feedback_id)`. `signal` (`choice` | `approval` |
`performance`), `reason_code`, `reason_detail`, `actor`, `created_at`.
**Invariant:** the three signals are stored as three row kinds and are never reduced to a
single score at write time (F13).

### `brand_creative_memory`
`(brand_id, memory_id)`. What this brand has already made, what it rejected and why —
so a later campaign does not re-propose a rejected territory.

## Non-brand tables

### `creative_priors` (slow clock, global)
| Column | Notes |
|---|---|
| `prior_id` | PK |
| `statement` | the effect, stated falsifiably |
| `effect_size` | with its unit |
| `population` | who it was measured on |
| `sample_size` | |
| `source_url`, `source_title`, `published_at` | |
| `limitations` | NOT NULL |
| `category_scope`, `market_scope` | where it is allowed to apply |

Seeded in F2 from published effectiveness research. A prior with no citation is not a prior.

### `ext_*` (external artifacts — **no `brand_id`**, N3)

- `ext_ads` — `(platform, ad_ext_id)` PK. The artifact as the platform describes it, plus
  `rights_class` (`analysis_only | showable`) and `retention_until`, both NOT NULL.
- `ext_ad_extractions` — `(platform, ad_ext_id, extractor_version)` PK. **N5: this key is
  the dedupe gate.** An artifact already extracted at the current `extractor_version` is
  never re-extracted.
- `ext_ad_longevity` — `(platform, ad_ext_id, checked_at)`. Append-only `is_active`
  history; how long an ad kept running is our cheapest proxy for whether it worked.
- `ext_creators`, `ext_audience_signals` — same rule: no brand attribution.

An `ext_*` row with `rights_class = analysis_only` must never reach a customer-facing
response. Tested, not commented.

### `research_cache`
PK `(lane, params_hash, market, freshness_bucket)`, with `payload`, `fetched_at`,
`expires_at`. TTL is set by the clock the lane belongs to, not globally.

### `llm_calls`
`(call_id)` with `campaign_id`, `prompt_name`, `prompt_version`, `model_id`,
`input_tokens`, `output_tokens`, `cost_micros`, `latency_ms`, `retries`, `ok`. Cost is
attributed per campaign from F3 onward, so a quality change can be priced.

### `gateway_calls`
`(call_id)` with `campaign_id`, `lane`, `tool`, `params_hash`, `latency_ms`,
`cost_micros`, `cache_hit`, `http_status`. Every egress call lands here (N8).

## Existing tables (read-only to this service)

Named for the handoff only. Columns deliberately not written from memory — **BLOCKED** on
Spanner read access.

| Table | Used for |
|---|---|
| `brand_guides` | brand context input |
| `amazon_products` | product context input |
| `brand_references` | reference imagery |
| `post_table` | prior output history |
| `reference_frames`, `bg_masters`, `clippedVersions`, `joborders` | the render handoff (F12) |
