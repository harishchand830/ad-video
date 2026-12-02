# F0 — Scaffolding

- **Status:** complete
- **Date:** 2026-12-02

## Goal

A repository that can hold the project honestly: the directory structure, the six docs,
config, secrets, logging, the test harness and a health endpoint. **No feature logic.**

Phase 0's job is to make the invariants enforceable before there is any code to enforce
them against, so that F1 onwards cannot quietly violate them.

## Scope

In:

- The directory tree from BOOTSTRAP §3, with a module docstring in each placeholder file
  naming what will live there and which feature fills it.
- `config.py` — the single env reader, failing loudly, with Path B keyfile validation.
- `secrets.py` — the single Secret Manager caller, prefetch + in-memory cache, no value
  in any error message.
- `logging.py` — JSON formatter plus a redacting filter installed on the handler.
- `app.py` + `api/health.py` — the ASGI factory and the health endpoint.
- The six docs, three ADRs, `progress.md`, `CLAUDE.md`, `BOOTSTRAP.md`, `README.md`.
- `.github/workflows/ci.yml` — lint then test, no live calls.
- `Makefile`, `pyproject.toml` (pinned), `.pre-commit-config.yaml`, `.env.example`,
  `.gitignore`.
- Structural tests: config, secrets, logging redaction, module boundaries, repo hygiene,
  health.

Out: every domain model, repository, lane, gate, prompt and connector. Those are F1+.

## Decisions taken here

1. **Two modules beyond the brief's list**, both pure wiring: `app.py` and
   `api/health.py`. The brief requires a health endpoint but lists no module for it, and
   `api/` is routers-only. Recorded in `docs/architecture.md` §4.
2. **Dependencies kept to six runtime packages**, each with a one-line reason in
   `pyproject.toml`: fastapi, uvicorn, pydantic, pydantic-settings, google-auth,
   google-cloud-secret-manager. `structlog` was considered and dropped — stdlib `logging`
   with one filter and one formatter does the job, and the redaction filter is easier to
   test on a `LogRecord`.
3. **Boundary rules are tested by walking the AST of `src/`**, not by listing known
   files, so they apply to modules that do not exist yet. Backed up by a ruff
   `banned-api` rule for the HTTP clients.
4. **`extra="forbid"` on `Settings`** so a typo in a `.env` key fails rather than being
   ignored. Note: pydantic-settings only sees declared fields in the OS environment, so a
   typo'd *OS* variable cannot be detected — the test covers the `.env` file case, which
   is the real local-dev artifact.
5. **Vertex model IDs ship unset** (N9). `config.py` does not default them; F3 fills them
   after verifying against the live catalog and dates the entry in
   `docs/external-apis.md`.
6. **Python 3.14 locally** against a `>=3.12` floor; `ruff`/`mypy` target `py312`.

## Acceptance

- [x] `make lint` clean — ruff format, ruff check, `mypy --strict src` (67 files).
- [x] `make test` green — 31 tests, nothing skipped, nothing xfailed.
- [x] `make run` serves `GET /health` → `200`, reporting config names and only
      non-sensitive values.
- [x] All six docs carry real content.
- [x] `progress.md` has its first entry.
- [x] No secret, credential or customer identifier in the diff.

## Note on process

BOOTSTRAP §0.2 requires the plan before the code. F0 is the one feature whose plan is the
brief itself — §3 specifies the tree and the acceptance criteria verbatim — so this file
records the decisions taken while executing it rather than proposing an approach. Every
feature from F1 gets its plan written and reviewed before the first line of code.
