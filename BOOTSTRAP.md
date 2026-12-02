# BOOTSTRAP — Ad Storyline Engine

The standing brief for the project, as given. Read it fully before starting a session.
`CLAUDE.md` is the operating contract derived from it; where this file and `CLAUDE.md`
disagree, that is a bug.

---

## 0. How to use this document

Rules for working from it:

1. **Phase 0 first.** Create the repo skeleton, the docs, the config and the test harness. Write no feature logic until Phase 0 is committed.
2. **Plan before every feature.** For each feature `F*` below, write `docs/plans/F<n>-<slug>.md` first, get it approved, then implement. No exceptions.
3. **One feature per branch, one concern per commit.** Never bundle a refactor with a feature.
4. **Never silently work around a blocker.** If you need a credential, an API key, an enabled GCP service, a schema permission, a decision, or anything you cannot reach — **stop and ask**. Section 10 lists the expected ones. Do not stub it out, do not fake it, do not comment it out and move on. Say: *"BLOCKED: I need X because Y. Here is how to give it to me."*
5. **Never rewrite working code to suit new code.** If an existing module is in your way, say so and propose the change in the plan. Do not unilaterally refactor.

---

## 1. What we are building

A service that takes **brand + product + intent** and returns **3–5 ranked ad-video storylines, each with a falsifiable hypothesis and traceable evidence**, in a form our existing render pipeline can actually produce.

It is not a script generator. The differentiation is three things, in order:

1. **Evidence** — every rationale resolves to a real source with a date, a sample and its limitations.
2. **Producibility** — every shot is marked product-locked or free, so the concept maps onto `reference_frames` / `bg_masters` and can be rendered.
3. **Learning** — customer choices and campaign outcomes are kept as three separate signals and feed ranking.

The full architecture is on the Miro board and must be mirrored into `docs/architecture.md` in Phase 0.

**Hold this in mind throughout:** story generation is the easy, demo-able part. A competent model writes a plausible script from the brief alone. If the project ends up measured by how good the first demo script reads, we have built the wrong thing. The evidence layer, the producibility gate and the feedback loop are the product.

---

## 2. Non-negotiables

These are invariants. Encode them as tests, not as comments.

| # | Invariant | Enforced by |
|---|---|---|
| N1 | A product claim may reach a script **only** if its provenance is `verified`. `observed` and `supplied` never become claims. | `ClaimGate`, unit tests |
| N2 | The four claim types — `fact`, `observation`, `prior`, `hypothesis` — are never merged or coerced. | Schema enum + gate test |
| N3 | `ext_*` tables carry **no `brand_id`**. Nothing brand-owned ever crosses a tenant boundary. | Schema review + repo test |
| N4 | Every brand-scoped read is filtered by `brand_id` at the repository layer, never by the caller. | Repository base class + test |
| N5 | Extraction is keyed `(platform, ad_ext_id, extractor_version)`. Never re-extract an artifact already extracted at the current version. | Dedupe gate + test |
| N6 | No secret value is ever written to a file, a log, a test fixture, or the repo. | `.gitignore`, pre-commit secret scan, log redaction |
| N7 | The online request path never blocks on research. It returns a `job_id`. | API contract test |
| N8 | Every external call goes through the tool gateway — budgeted, rate-limited, logged. No module calls `requests`/`httpx` directly against a third party. | Lint rule + test |
| N9 | No model ID, no cost figure and no API field list is hardcoded from memory. Config values, verified against live docs. | Config + `docs/external-apis.md` |

---

## 3. Phase 0 — repo scaffolding

The directory layout is as built; see `docs/architecture.md` §4 for what each package owns.
Two modules were added beyond the brief's list, both pure wiring: `src/storyline/app.py`
(the ASGI factory) and `src/storyline/api/health.py` (the health endpoint the Phase 0
acceptance criteria require).

### Phase 0 acceptance

- `make setup && make lint && make test` is green with zero feature code.
- `docs/architecture.md`, `docs/data-model.md`, `docs/external-apis.md`, `docs/security.md`, `docs/agents.md`, `docs/testing.md` all exist with real content, not placeholders.
- `progress.md` has its first entry.
- A health endpoint returns `200` and reports which config it loaded (names, never values).

---

## 4. CLAUDE.md

`CLAUDE.md` is the contract re-read every session: project summary, commands, architecture
rules, code style, the "never" list and the session protocol. It is updated in the same
commit as any change to a command, a rule, a directory or an invariant.

---

## 5. Security, credentials and secrets

### 5.1 The approach

At runtime the service reads secret **values** from **Google Cloud Secret Manager**. The environment carries only secret **names** and non-sensitive config.

```
env  →  secret NAMES + project id + region        (safe to commit as .env.example)
GCP  →  secret VALUES, fetched at startup, cached in memory, never written to disk
```

### 5.2 Two authentication paths — build both, prefer the first

**Path A — Cloud Run / any GCP compute (production).** No key file at all. Attach a service account to the service and use Application Default Credentials. `google.auth.default()` picks it up.

> **Flagged deliberately.** A long-lived private key in a JSON file is the single most common way credentials leak. On Cloud Run it is also unnecessary — the attached service account gives the same access with no key to steal, rotate or accidentally commit. **Recommendation: Path A in every deployed environment, Path B for local development only.** Path B in production needs key rotation and an explicit decision recorded in `docs/decisions/`. See ADR-0001.

**Path B — local development.** A service-account JSON with these fields:

```
type, project_id, private_key_id, private_key, client_email,
client_id, auth_uri, token_uri, auth_provider_x509_cert_url,
client_x509_cert_url, universe_domain
```

Rules for Path B, all enforced in code:

- The file lives **outside the repo**. Its path comes from `GOOGLE_APPLICATION_CREDENTIALS`.
- `*.json` credentials patterns are in `.gitignore` and in a pre-commit secret scan.
- `config.py` fails loudly at startup if the path is set but unreadable. It never falls back silently.
- The loaded credential object is never logged, serialised, or put in an error message.

### 5.3 Secret Manager access

`secrets.py` exposes one store. Fetch at startup, cache in memory, never re-read per request. Fail fast and loudly if a required secret is missing — never default to empty string.

Secrets to create (names in env, values in Secret Manager):
`meta-ad-library-token`, `youtube-api-key`, `instagram-graph-token`, `reddit-client-secret`, `vertex-sa` *(only if Path B)*, plus any scraper vendor token if that decision is taken.

### 5.4 Other security requirements

- **Log redaction**: `logging.py` installs a filter that masks anything matching token/key/secret/password patterns. Test it.
- **Tenancy**: `repositories/base.py` takes `brand_id` in its constructor and injects it into every query. A repository method that accepts a caller-supplied `brand_id` is a bug.
- **Data rights**: every `ext_*` row carries `rights_class` (`analysis_only | showable`) and `retention_until`. A row marked `analysis_only` must never reach a customer-facing response. Test this.
- **PII**: audience-voice text is mined for structure, not stored verbatim where avoidable. Store a hash plus the extracted fields.
- **Deletion**: a brand deletion must remove all brand-scoped rows. `ext_*` is unaffected by design — written down in `docs/security.md`.

---

## 6. progress.md and CLAUDE.md upkeep

`progress.md` is **append-only**. Never edit or delete an earlier entry. One entry per working session or per merged feature, newest at the bottom, with: **Did**, **Decisions**, **Blocked / asked for**, **Tests**, **Next**.

Update `CLAUDE.md` in the same commit whenever a command, a rule, a directory or an invariant changes. If `CLAUDE.md` and the code disagree, that is a bug.

---

## 7. Feature build order

Each feature: **plan → review → implement → test → update progress.md**. Do not start `F<n+1>` until `F<n>` is merged and green.

The order is deliberate — the cheap evidence ships before the expensive pipes, and the test that could kill the project runs early.

### F0 — Scaffolding
Phase 0 above. Repo, docs, config, secrets, logging, CI, test harness, health endpoint.
**Done when**: `make test` green on an empty feature set; all six docs real.

### F1 — Domain model and data model
All `domain/` models with their invariants. Full Spanner DDL for the new tables in `docs/data-model.md` plus migration files. Repositories with tenant scoping.
**Tests**: invariant tests per model; repository tenancy test; Spanner emulator integration test.
**Done when**: a campaign, an evidence item and a concept can be written and read back under the emulator.

### F2 — Benchmark set + Creative Priors Library
~20 frozen campaign fixtures in `eval/benchmarks/` across categories and durations. `creative_priors` seeded from published effectiveness research — each row carrying its statement, effect size, population, sample size, source URL, publication date and limitations.
**This ships before any connector.** It is what makes release 1 explainable and it is the baseline the entire research layer must beat.
**Done when**: the eval harness can load all 20 fixtures and the priors table is populated with cited rows.

### F3 — LLM client + prompt discipline
One wrapper over Vertex. Structured output with schema validation. Retries with backoff. Token and cost accounting per call, attributed to a `campaign_id`. Prompts as versioned files.
**Model IDs are config, not literals** — verify the available IDs against the live Vertex model catalog at setup time and record what you found, with the date, in `docs/external-apis.md`. Do not trust any model ID written in this brief or recalled from training.
**Tests**: schema-validation tests; retry tests; a golden test that asserts *shape and constraints*, never exact wording.

### F4 — Context builder
Read brand, product and intent. Vision over product images. Three-way provenance tagging. Gap detection — mark what was inferred rather than supplied.
**Tests**: provenance invariant (N1); gap detection; a thin-brand fixture, because that is our common case.

### F5 — Generation v1 (no research)
Duration-specific structures — 5s one beat, 15s hook/demo/payoff, 30s setup/turn/resolve. Territories → beats → shots → keyframe prompts. `product_lock` per shot. The hypothesis object.
**This is variant B of the kill test.** Context + priors, no external research.
**Done when**: 5 structurally different concepts come back for a benchmark fixture, each with a falsifiable hypothesis.

### F6 — Gates and ranking
Claim gate, brand/policy gate, producibility gate. Then rubric → pairwise → MMR diversity selection of 5 from 8.
**No hand-picked weights.** Hard gates reject; the rubric scores; pairwise orders; MMR diversifies. Learned ranking comes later, from real choice data.
**Tests**: every gate rejects its specific failure case; MMR actually increases pairwise distance; zero claim violations across all 20 benchmarks.

### F7 — THE KILL TEST ⚠
Hand-collect research for 5 benchmark campaigns — a human, a browser, a spreadsheet. No pipeline. Run variant C against variant B, blind, with two marketers.

**Stop here and report the result before building F8.**

If hand-researched stories do not beat priors-only stories, do not build the ingestion pipeline. Ship the priors product and we reinvest the quarter. This gate exists precisely so we find that out in a fortnight rather than a quarter.

### F8 — Research planner + gateway + cache
Lane selection, freshness SLA, per-campaign call budget. The gateway as sole egress: allowlist, rate limits, call logging, budget enforcement. Cache keyed `(lane, params_hash, market, freshness_bucket)` with TTL by clock.
**Tests**: budget is enforced; gateway refuses a non-allowlisted host; cache hit/miss/expiry.

### F9 — Lanes and evidence builder
Each lane behind one interface, returning structured evidence rather than prose. Evidence builder writes `evidence_items` with claim type, source, date, geography, sample, confidence, `decays_at`, limitations.
Start with the lanes that work for our market: priors, audience (YouTube comments + Reddit), creator (IG `business_discovery` + YouTube), trend (BigQuery), context (weather/calendar). Competitor lane depends on the India sourcing decision — see §10.
**Tests**: each lane emits valid evidence; staleness marking; a lane failure degrades the pack rather than failing the request.

### F10 — Offline ingestion
Scheduler, connectors, raw + rights store, dedupe gate, multimodal extraction on scene cuts, longevity re-check, vector indexing.
**Tests**: N5 — an artifact already extracted at the current `extractor_version` is skipped; rights class survives the round trip.

### F11 — Async job pipeline and API
`POST /campaigns/{id}/recommendations` returns a `job_id`. Progress streaming. Full traceability: `brand → product → campaign → research job → evidence → concept → storyboard → feedback`.
**Tests**: N7 — the request path never blocks; a job failure is recoverable and reportable.

### F12 — Production handoff
Write `concept_beats` out to `reference_frames` → `bg_masters` → `clippedVersions` → `joborders`. Field mapping is in `docs/architecture.md`.
**Tests**: a generated concept produces a valid render job; a product-locked shot always carries a real catalogue image reference.

### F13 — Feedback and learning
Structured rejection reasons, not a thumbs-down. Brand creative memory. Choice, approval and performance kept as three separate signals.
**Tests**: the three signals cannot be collapsed into one score.

---

## 8. Research agent design

Full write-up in `docs/agents.md`, written before F8/F9. In summary: our own `Lane`
protocol with any framework behind the seam; the six lanes in parallel and everything
after the fan-out sequential; gates never parallel; no shared mutable state between lanes
and the evidence pack as the only hand-off; per-lane tool allowlists and budgets held by
the gateway; prompts as versioned files with explicit refusals, extraction separate from
judgement, and the evaluator never seeing the generator's reasoning.

---

## 9. Testing

Full write-up in `docs/testing.md`, written in Phase 0. Unit tests carry the bulk;
contract tests parse recorded fixtures and CI never makes a live third-party call;
integration runs on the Spanner emulator; prompt tests assert shape and constraints, never
wording; evals live in `eval/` with their own command and cadence.

Coverage is a signal, not a target. A gate with 100% coverage and no adversarial case is untested.

---

## 10. Blockers — ask, do not bypass

**Credentials and access**
- GCP service-account JSON for local dev, plus confirmation of which path (§5.2) we use in production.
- Spanner instance/database IDs and read access to the existing tables: `brand_guides`, `amazon_products`, `brand_references`, `post_table`, `reference_frames`, `bg_masters`.
- Permission to create new tables, and whether they go in the existing database or a new one.
- Which GCP services are enabled: Vertex AI, Secret Manager, Cloud Run, Pub/Sub, Cloud Scheduler, BigQuery.
- Meta Ad Library API access (needs ID verification, allow ~2 weeks — start this early).
- YouTube Data API key; Instagram Graph token plus an IG professional account; Reddit OAuth app.

**Decisions**
- **India competitor-ad sourcing.** The free official sources do not cover India: Meta's Ad Library API returns commercial ads for EU/UK only, Google's transparency BigQuery dataset stops at the EEA plus Turkey, and TikTok is banned in India. Covering India means a paid scraper and a ToS decision. **Do not build the competitor lane's India path until this is decided.** Build the lane with the EU/UK and YouTube paths and leave the India adapter as a declared gap.
- Production credential path (§5.2).
- Which Vertex model IDs, confirmed against the live catalog.
- Who the two creative reviewers are for the eval loop. Without them there is no ground truth and quality stays an opinion.

**Never do instead of asking**: fabricate a fixture and call it real data; hardcode a credential; skip a test to make CI pass; disable a gate; invent an API field; guess a model ID or a price.

---

## 11. Definition of done

A feature is done when all of these hold:

- [ ] `docs/plans/F<n>-<slug>.md` existed before the first line of code
- [ ] `make lint` and `mypy --strict src/` clean
- [ ] `make test` green — nothing skipped, nothing xfailed without a linked issue
- [ ] New invariants have adversarial tests, not just happy-path
- [ ] No secret, credential or customer identifier anywhere in the diff
- [ ] No module boundary violated
- [ ] No existing working code rewritten without an approved plan entry
- [ ] `progress.md` appended; `CLAUDE.md` updated if anything structural changed
- [ ] An ADR written for any decision a future engineer would otherwise have to guess at
