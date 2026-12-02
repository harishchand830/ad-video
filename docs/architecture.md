# Architecture

> Mirrors the design on the Miro board. **Gap:** the board itself has not been read in
> this repo yet — the two places where it carries detail this document cannot reconstruct
> are marked **BOARD** below (the F12 field mapping, and the stage-by-stage UI flow).
> Reconcile before F12.

## 1. What the service does

`brand + product + intent` → **3–5 ranked storylines**, each carrying a falsifiable
hypothesis and evidence that resolves to a real source, in a form the existing render
pipeline can produce.

Three things are the product, in this order:

1. **Evidence** — every rationale resolves to a source with a date, a sample and its limits.
2. **Producibility** — every shot is product-locked or free, so it maps onto
   `reference_frames` / `bg_masters` and can actually be rendered.
3. **Learning** — choice, approval and performance are kept as three separate signals
   and feed ranking.

Story generation is the easy part. If the project is judged by how the first demo script
reads, we have built the wrong thing.

## 2. Three clocks

The system is layered by how often knowledge changes. Mixing the clocks is what makes
this kind of service expensive and slow.

| Clock | Changes every | Holds | Code |
|---|---|---|---|
| **Slow** | Months | Creative priors, category grammar, producibility envelope | `knowledge/` |
| **Medium** | Days | Ingested competitor/creator ad artifacts, extractions, longevity | `ingestion/` |
| **Fast** | Per request | Lane research, evidence pack, concepts | `research/`, `creative/` |

The online request path touches the fast clock only, and never blocks on it (N7).

## 3. Request flow

```
POST /campaigns/{id}/recommendations
  └─ returns job_id immediately (N7)

worker:
  context ──► plan ──► [ LANES IN PARALLEL ] ──► evidence pack ──► insight
                        priors                   (immutable)
                        competitor
                        audience        ──► hypothesis ──► territories ──► storyboard
                        creator
                        trend                      └─► gates (ordered, never parallel)
                        context                          claim ─► brand ─► producibility
                                                               └─► rank: rubric ─► pairwise ─► MMR
                                                                      └─► 5 concepts
```

- Lanes are genuinely independent and fan out with `asyncio.gather(..., return_exceptions=True)`.
  A lane that fails contributes no evidence and a recorded failure; it does not fail the request.
- Everything after the fan-out is sequential, because each step consumes the previous output.
- Gates are never parallel: they are cheap, ordered, and a claim-gate rejection makes the
  rest moot.
- Every hand-off between stages is a typed object. A stage that returns prose is a bug.

See `docs/agents.md` for the orchestration, memory and tool-access design.

## 4. Layers and dependency direction

Dependency direction is one-way. Breaking it is a blocker to raise, not something to
work around.

```
api/  ─►  services (context, research, creative, gates, ranking)  ─►  repositories/  ─►  Spanner
                                   │
domain/  ◄── imported by everything, imports nothing from this project
```

| Package | Responsibility |
|---|---|
| `api/` | FastAPI routers. Parse, delegate, serialise. No business logic. |
| `domain/` | Pure models and their invariants. No I/O, no project imports. |
| `repositories/` | Spanner access, one class per aggregate, brand-scoped at this layer (N4). |
| `context/` | Build `BrandContext` / `ProductContext` / `CampaignContext`; tag provenance. |
| `knowledge/` | The slow clock: priors, category grammar, producibility envelope. |
| `research/` | Planner, gateway, cache, lanes, evidence builder. |
| `ingestion/` | Offline connectors, dedupe, multimodal extraction, longevity. |
| `creative/` | Insight, hypothesis, territories, storyboard. |
| `gates/` | Claim, brand/policy, producibility. Hard rejects. |
| `ranking/` | Rubric, pairwise, MMR diversity. |
| `llm/` | The one model wrapper, the prompt files, the output schemas. |
| `jobs/` | Async workers and handlers. |

Phase 0 adds two modules not listed in BOOTSTRAP §3, both pure wiring:
`app.py` (the ASGI factory) and `api/health.py` (the health endpoint required by the
Phase 0 acceptance criteria).

## 5. Single-entry-point modules

Exactly one module may do each of these jobs. Enforced by
`tests/unit/test_module_boundaries.py`, not by convention.

| Job | The only module allowed |
|---|---|
| Read environment variables | `config.py` |
| Talk to Secret Manager | `secrets.py` |
| Call a model | `llm/client.py` |
| Make a third-party network call | `research/gateway.py` |

## 6. Evidence

An `EvidenceItem` is the unit of traceability. It carries a claim type
(`fact` / `observation` / `prior` / `hypothesis`, never merged or coerced — N2), the
source, the date, the geography, the sample size, a confidence, a `decays_at` and the
stated limitations.

Provenance is separate from claim type and has three values: `observed` (read off an
image or a video), `supplied` (given to us by the brand), `verified` (traceable to a
spec sheet, a filing or a cited study). **Only `verified` may reach a product claim in a
script (N1).** `observed` and `supplied` are never promoted.

## 7. Producibility and the render handoff

Every shot is marked `product_locked` or free. A product-locked shot must reference a
real catalogue image; a free shot may be generated.

Output path into the existing pipeline:

```
concept_beats ─► reference_frames ─► bg_masters ─► clippedVersions ─► joborders
```

**BOARD / BLOCKED:** the column-level field mapping for these four tables is on the Miro
board and requires read access to the existing Spanner schema. It is not reproduced here
from memory. F12 cannot start until it is written down in this section.

## 8. Tenancy

`ext_*` tables hold external, non-brand-owned artifacts and carry **no `brand_id`** (N3).
Everything brand-owned is scoped at the repository layer by a `brand_id` injected in the
constructor (N4). Nothing brand-owned crosses a tenant boundary; nothing in `ext_*` is
brand-attributed. A brand deletion removes every brand-scoped row and leaves `ext_*`
untouched, by design — see `docs/security.md`.

## 9. Learning

Three signals, kept separate and never collapsed into one score:

| Signal | Means |
|---|---|
| **Choice** | The customer picked this concept over the others shown. |
| **Approval** | The concept survived internal brand review. |
| **Performance** | The rendered ad's campaign outcome. |

Rejections are structured reasons, not a thumbs-down. Learned ranking comes later, from
real choice data — never from hand-picked weights.
