# Progress log

Append-only. Never edit or delete an earlier entry. Newest at the bottom.
One entry per working session or per merged feature.

Template:

```
## YYYY-MM-DD HH:MM IST — F<n> <short title>

**Did**
- ...

**Decisions**
- ... (link an ADR if a future engineer would otherwise have to guess)

**Blocked / asked for**
- ... (who was asked, when)

**Tests**
- N new tests. `make test` <green|red>. Coverage on <module> X%.

**Next**
- ...
```

---

## 2026-12-02 — F0 not started

Repo not yet scaffolded. Brief is in `BOOTSTRAP.md`, architecture in `docs/architecture.md`,
operating contract in `CLAUDE.md`. First task is Phase 0 and nothing else.

**Blocked / asked for**
- GCP service-account JSON for local dev, and confirmation of the production credential path.
- Spanner instance/database IDs and read access to the existing tables.
- Confirmation of which GCP services are enabled.

---

## 2026-12-02 17:40 IST — F0 Scaffolding

**Did**
- Created the repo skeleton from BOOTSTRAP §3: `src/storyline/` with every package and a
  module docstring in each placeholder naming what lives there and which feature fills it;
  `tests/` mirroring it; `eval/` separate from `tests/`.
- `config.py` — the single env reader. Required settings have no defaults; an empty string
  fails validation; `extra="forbid"`; a set-but-unreadable
  `GOOGLE_APPLICATION_CREDENTIALS` raises rather than falling back to ADC.
- `secrets.py` — the single Secret Manager caller. `SecretStore.prefetch` at startup,
  in-memory cache, `SecretMissingError` carrying the name and never the value or the
  provider's error text.
- `logging.py` — JSON formatter plus `RedactingFilter` on the one root handler: key=value
  credential forms, bearer headers, PEM private-key blocks, and any structured field whose
  key marks it sensitive.
- `app.py` + `api/health.py` — ASGI factory and the health endpoint. Startup prefetches
  every secret name in deployed environments so a missing secret fails before serving.
- Six docs with real content: architecture, data-model, external-apis, security, agents,
  testing. Three ADRs. `BOOTSTRAP.md` and `CLAUDE.md` in the repo.
- CI (`.github/workflows/ci.yml`): lint then test on push and pull request. It makes no
  live third-party or GCP call, by design.
- Tooling: pinned `pyproject.toml`, `Makefile`, `.pre-commit-config.yaml` (ruff, mypy,
  detect-secrets, detect-private-key), `.env.example` with names only, `.gitignore`
  covering every credential pattern.

**Decisions**
- ADR-0001: ADC in every deployed environment, service-account JSON for local dev only.
- ADR-0002: our own `Lane` protocol, framework behind the seam.
- ADR-0003: cited priors library and the kill test before any ingestion work.
- Two modules added beyond the brief's list, both pure wiring: `app.py` and
  `api/health.py`. The brief requires a health endpoint but lists no module for it.
  Recorded in `docs/architecture.md` §4 and in the F0 plan.
- `structlog` considered and dropped. Stdlib `logging` with one filter and one formatter
  does the job and the filter is easier to test on a `LogRecord` directly.
- Boundary rules (N8 and the four single-entry-point modules) are tested by walking the
  AST of every file in `src/`, so they bind code that does not exist yet.
- Vertex model IDs ship **unset** (N9). F3 fills them from the live catalog and dates the
  entry in `docs/external-apis.md`.
- Pre-commit hook revisions were checked against the live tag lists rather than recalled.
- Local toolchain is Python 3.14.5 against a `>=3.12` floor.

**Blocked / asked for**
- **Spanner**: instance and database IDs, read access to `brand_guides`,
  `amazon_products`, `brand_references`, `post_table`, `reference_frames`, `bg_masters`,
  and permission to create new tables — plus whether they go in the existing database or a
  new one. `docs/data-model.md` lists the existing tables by name only; their columns are
  deliberately not written from memory. **F1 cannot start without this.**
- **Miro board**: `docs/architecture.md` is reconstructed from the brief. Two places need
  the board — the F12 field mapping into `reference_frames` / `bg_masters` /
  `clippedVersions` / `joborders`, and the stage-by-stage UI flow. Both marked **BOARD**
  in that file. F12 cannot start without the mapping.
- **Production credential path**: ADR-0001 records Path A (ADC) as accepted pending
  explicit confirmation. Say if you want Path B in production instead and it gets built
  that way, with rotation and a superseding ADR.
- **GCP**: confirmation of which services are enabled — Vertex AI, Secret Manager, Cloud
  Run, Pub/Sub, Cloud Scheduler, BigQuery. Nothing in F0 calls them, so nothing is blocked
  yet; F3 needs Vertex and Secret Manager.
- **Meta Ad Library access** — ID verification has a ~2 week lead time. Worth starting now
  even though F9 is far out.
- **Two named creative reviewers** for the eval loop. Without them F7, the kill test, has
  no ground truth.
- **India competitor-ad sourcing** — still open, as expected. The competitor lane's India
  adapter stays a declared gap.

**Tests**
- 31 unit tests. `make test` green, nothing skipped or xfailed.
- `make lint` clean: ruff format, ruff check, `mypy --strict src` over 67 files.
- `GET /health` verified live: `200`, config names reported, no sensitive value in the body.
- No coverage number quoted deliberately: there is no feature code to cover, so the
  figure would be meaningless.

**Next**
- F1 — domain model, Spanner DDL and tenant-scoped repositories. Plan first, as
  `docs/plans/F1-domain-and-data-model.md`. Blocked on the Spanner access above.

---

## 2026-12-02 18:05 IST — F0 correction: recovered docs/architecture.md

**Did**
- Restored `docs/architecture.md` from commit `8951dc0` and re-applied only an additive
  section F (implementation layout). **I had overwritten it.** The seed commit landed at
  17:20, while this session was already writing scaffolding files, so the board mirror
  appeared on disk after I had read an empty directory and I wrote my own reconstruction
  over it. The real file — 800 lines, with verified API field lists, the real table and
  column names, and the §E field mapping into `reference_frames` / `bg_masters` /
  `clippedVersions` — is the source of truth and is back.
- Rewrote `docs/data-model.md` to defer to `architecture.md` §B instead of competing with
  it. My version had invented table names (`brands`, `products`, `concepts`) that
  contradict the board's (`storyline_campaigns`, `story_concepts`, `ext_ad_creatives`,
  `ext_creative_analysis`, …). It now holds only the conventions, the invariants the
  schema owns, and what is still blocked.
- Rewrote `docs/external-apis.md` around what the board already records — YouTube's
  100 calls/day `search.list` cap, the 30-day expiry on the BigQuery trends partitions,
  Meta's EU/UK-only commercial coverage, the TikTok and IG constraints — each marked
  **from the board, undated**, which is traceable but not yet verified. Vertex model IDs
  stay unset.
- `docs/agents.md`: the audience/creator lane budgets now name the real bottleneck (the
  `search.list` cap), not a guess.
- `docs/CLAUDE.md` and `docs/progress.md` are now one-line pointers to the root
  `CLAUDE.md` and this file, which are the paths `BOOTSTRAP.md` §3 specifies. Their
  content is preserved: the root `CLAUDE.md` is a superset of the seed, and the seed
  progress entry is the first entry above.

**Corrections to the entry above**
- "Miro board: `docs/architecture.md` is reconstructed from the brief" — **wrong**, and
  the cause was my overwrite. There is no outstanding board gap.
- "F12 cannot start without the mapping" — **wrong**. §E has the mapping, column by
  column.
- The Spanner blocker is narrower than stated: §B4 gives the existing tables' columns, so
  F1 needs *access* to confirm them against the live schema, not a description of them.

**Decisions**
- `architecture.md` §B is the single source of truth for the schema. `data-model.md` does
  not restate it; a second copy of a schema is a second thing to drift.

**Blocked / asked for**
- Unchanged from the entry above, minus the board: Spanner IDs and read access,
  table-creation permission and which database, production credential path confirmation,
  GCP service enablement, Meta Ad Library access (~2 week lead time), two named creative
  reviewers, India sourcing.
- **New:** nothing in this repo is a working tree you should edit while a session is
  running. If you commit or change files mid-session, tell me — the only reason this was
  caught is that `git log` showed a commit I had not made.

**Tests**
- Docs only. `make lint` clean, `make test` green at 31 tests, unchanged.

**Next**
- F1 — domain model, Spanner DDL and tenant-scoped repositories, against the real table
  names in §B. Plan first, as `docs/plans/F1-domain-and-data-model.md`.
