# Data model

**The table list and the columns live in `docs/architecture.md` §B**, mirrored from the
Miro board. That is the source of truth and this file does not restate it — a second copy
of a schema is a second thing to drift.

This file holds what §B does not: the conventions the DDL follows, the invariants the
schema is responsible for, and what is still open. **The DDL and the migrations land in
F1.**

## Where each table group lives

| Group | Tables | Clock | Tenancy |
|---|---|---|---|
| Shared external intelligence | `ext_*` (§B1) | medium | **no `brand_id`** (N3) |
| Curated knowledge | `creative_priors`, `category_grammar`, `producibility_profile` (§B2) | slow | global, human-owned |
| Per-campaign | `storyline_campaigns`, `research_plans`, `research_cache`, `evidence_items`, `story_concepts`, `concept_beats`, `concept_claims`, `concept_evidence`, `concept_feedback`, `campaign_outcomes` (§B3) | fast | brand-scoped |
| Eval | `eval_benchmarks`, `eval_runs` (§B3) | — | global |
| Existing, read-only | §B4 | — | brand-scoped by their own schema |

## Conventions the DDL follows

- Keys are `STRING(36)` UUIDs unless §B gives a natural key — `ext_*` tables use their
  platform-native keys, and that is deliberate: it is what makes extraction idempotent.
- Enums are stored as `STRING` and validated in `domain/enums.py`. A new value is a schema
  change, not a free-text write. The four `claim_type` values are never merged or coerced
  (N2) and `provenance` is never promoted in place (N1).
- Brand-scoped tables carry `brand_id` as the leading key column and interleave under the
  brand aggregate, so tenancy holds by key and not only by a `WHERE` clause (N4). The
  repository layer injects the filter; the caller never passes `brand_id`.
- `ext_*` tables carry **no `brand_id`**, are never interleaved under a brand table, and
  are never joined to one in a way that attributes an external artifact to a brand (N3).
- Every `ext_*` row carries `rights_class` (`analysis_only | showable`) and
  `retention_until`, both NOT NULL. `analysis_only` never reaches a customer-facing
  response, and a derived row inherits its source's class.
- `limitations` on `evidence_items` is NOT NULL. An item with no stated limits is not
  evidence.
- Snapshot tables (`ext_ad_activity_snapshots`, `ext_trend_signals`) are append-only and
  date-keyed. `ext_trend_signals` exists because the BigQuery trends partitions expire
  after 30 days — the snapshot is the history.
- `ext_creative_analysis` is keyed `(platform, ad_ext_id, extractor_version)`. That key
  **is** the no-re-extract gate (N5): extract once per ad per extractor version, forever.
  A model-version bump is the only thing that causes a re-extract.
- Vector columns are marked `~` in §B. The index choice is an F1 decision, recorded in an
  ADR once the emulator confirms what Spanner supports at our version.

## Deletion

A brand deletion removes every brand-scoped row. Because those tables interleave under the
brand aggregate the cascade is structural, not a list of `DELETE` statements to keep in
sync.

`ext_*` is unaffected by design: it holds external artifacts that were never brand-owned
and carry no `brand_id`, so there is nothing of that brand's in them. Written down in
`docs/security.md` §7 so it is not mistaken for an incomplete deletion.

## Open — needed before F1

- **BLOCKED:** Spanner instance and database IDs, and read access to the existing tables
  in §B4. The columns in §B4 come from the board; F1 must confirm them against the live
  schema before writing a repository against them.
- **BLOCKED:** permission to create new tables, and whether they go in the existing
  database or a new one. Interleaving choices depend on the answer.
- Whether `storyline_campaigns.entity_id` / `user_id` carry a customer identifier that
  must stay out of logs. If so, `logging.py` needs those field names in its redaction
  list, and that is an F1 change to `logging.py` plus a test.
