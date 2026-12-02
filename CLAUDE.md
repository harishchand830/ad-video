# CLAUDE.md — Ad Storyline Engine

> The operating contract. Keep it current: if a command, rule, directory or invariant
> changes, update this file **in the same commit**. If CLAUDE.md and the code disagree,
> that is a bug.

## Project

A service that takes brand + product + intent and returns 3–5 ranked ad-video storylines,
each with a falsifiable hypothesis and traceable evidence, in a form our existing render
pipeline (`reference_frames` → `bg_masters` → `clippedVersions` → `joborders`) can
actually produce. Not a script generator — the product is the evidence layer, the
producibility gate and the learning loop.

Full design: `docs/architecture.md` — sections A–E are the Miro board, mirrored; §F is how
it maps onto `src/`. **§B is the single source of truth for the schema**;
`docs/data-model.md` holds the conventions and the open questions, not a second copy of
the tables. Build order and working agreement: `BOOTSTRAP.md`.

## Session protocol

**At start**: read this file → last 3 entries of `progress.md` → the current
`docs/plans/F*.md`.
**At end**: append to `progress.md`, update this file if anything structural changed.

Plan before every feature: `docs/plans/F<n>-<slug>.md` exists and is approved before the
first line of code. One feature per branch, one concern per commit.

## Commands

```bash
make setup      # install deps, pre-commit hooks
make fmt        # ruff format + fix
make lint       # ruff + mypy --strict src/
make test       # pytest (unit + contract + integration)
make run        # local API on :8080
make eval       # benchmark harness — NOT part of make test

.venv/bin/python -m pytest tests/unit/test_logging.py::test_redacts_bearer_header -x -q
```

## Architecture rules

Dependency direction is one-way. Breaking it is a blocker to raise, not a thing to work
around.

```
api/ → services (context, research, creative, gates, ranking) → repositories/ → Spanner
domain/ imports nothing from this project
```

A repository never imports a service. If you need an import that breaks this, stop and say so.

Single-entry-point modules — nothing else may do these jobs:

| Job | The only module allowed to do it |
|---|---|
| Read environment variables | `config.py` |
| Talk to Secret Manager | `secrets.py` |
| Call a model | `llm/client.py` |
| Make a third-party network call | `research/gateway.py` |

Enforced by `tests/unit/test_module_boundaries.py`, which walks the AST of every file in
`src/`, plus a ruff `banned-api` rule on the HTTP clients.

Prompts live in `llm/prompts/` as versioned files. Never as inline strings.

`app.py` and `api/health.py` are pure wiring, added in F0 beyond the brief's module list.

## Invariants — enforced by tests, not comments

- **N1** A product claim reaches a script only if provenance is `verified`. `observed` and
  `supplied` never become claims.
- **N2** `fact` / `observation` / `prior` / `hypothesis` are never merged or coerced.
- **N3** `ext_*` tables carry no `brand_id`. Nothing brand-owned crosses a tenant boundary.
- **N4** Brand scoping happens in the repository layer, never from the caller.
- **N5** Extraction is keyed `(platform, ad_ext_id, extractor_version)`. Never re-extract
  at the current version.
- **N6** No secret value in a file, a log, a fixture or the repo.
- **N7** The online request path returns a `job_id` and never blocks on research.
- **N8** All external egress goes through the gateway — budgeted, rate-limited, logged.
- **N9** No model ID, cost figure or API field list hardcoded from memory. Config values,
  verified against live docs, dated in `docs/external-apis.md`.

## Code style

- Python 3.12+, full type hints, `ruff` + `ruff format`, `mypy --strict` on `src/`.
- Functions do one thing. If a function needs a comment to explain its middle, split it.
- Name things after the domain, not the pattern: `ClaimGate`, not
  `AbstractValidatorFactory`.
- Comments explain *why*. Never *what*. No commented-out code.
- No file over ~400 lines — split by responsibility, into a subfolder if needed.
- Boring and explicit beats clever. A new engineer should read any file top to bottom and
  follow it.
- `tests/` mirrors `src/` exactly.

## Never

- Rewrite or overwrite a working module to make new code fit. Propose it in the plan.
- `except: pass`, or swallow an exception without logging it with context.
- Commit a secret, a real credential, a customer identifier, or a `.env`.
- Add a dependency without a line in the plan saying why.
- Mark a task done with a failing or skipped test.
- Invent an API field, a model ID, a quota or a price. Look it up and cite it, or ask.
- Work around a blocker silently. Say **"BLOCKED: I need X because Y"** and stop.

## Secrets

Environment carries secret **names**. Secret Manager carries **values**, fetched once at
startup, cached in memory, never written to disk.

- **Production**: Cloud Run attached service account via ADC. No key file. (ADR-0001)
- **Local dev**: service-account JSON at `GOOGLE_APPLICATION_CREDENTIALS`, kept outside
  the repo.

`config.py` fails loudly if a required secret or credential is missing. It never defaults
to an empty string and never falls back silently.

## Current state

- **Phase**: F0 complete — scaffolding, docs, config, secrets, logging, health endpoint,
  structural tests. No feature logic.
- **Next**: F1 — domain model, Spanner DDL and tenant-scoped repositories, against the
  table and column names in `docs/architecture.md` §B. Blocked on Spanner instance and
  database IDs, read access to confirm the §B4 columns against the live schema, and
  table-creation permission.
- **Open decisions**: India competitor-ad sourcing (free official APIs do not cover
  India); production credential path confirmation; the two named creative reviewers for
  the eval loop. See `BOOTSTRAP.md` §10 and the last `progress.md` entry.
