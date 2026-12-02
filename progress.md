# Progress

Append-only. Never edit or delete an earlier entry. Newest at the bottom.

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
