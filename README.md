# Ad Storyline Engine

Takes **brand + product + intent** and returns **3–5 ranked ad-video storylines**, each
with a falsifiable hypothesis and evidence that resolves to a real source, in a form the
existing render pipeline can produce.

- Design: [`docs/architecture.md`](docs/architecture.md)
- Build order and working agreement: [`BOOTSTRAP.md`](BOOTSTRAP.md)
- Operating contract for every session: [`CLAUDE.md`](CLAUDE.md)
- Build log: [`progress.md`](progress.md)

**Phase: F0 — scaffolding.** There is no feature logic yet.

## Run it

Requires Python 3.12+.

```bash
make setup                 # venv, pinned deps, pre-commit hooks
cp .env.example .env       # then fill in the names and ids — never a secret value
make run                   # http://127.0.0.1:8080
curl -s localhost:8080/health
```

`/health` returns `200` and reports which configuration loaded: setting **names**, and
values only for the handful that are not sensitive.

Secret *values* come from Google Cloud Secret Manager at startup, never from the
environment and never from a file in this repo. In deployed environments authentication
is the attached service account via ADC; a service-account JSON is for local development
only and lives outside the repo. See [`docs/security.md`](docs/security.md).

## Commands

```bash
make setup   # install deps, pre-commit hooks
make fmt     # ruff format + fix
make lint    # ruff + mypy --strict src/
make test    # pytest: unit + contract + integration
make run     # local API
make eval    # benchmark harness — deliberately NOT part of make test
```

A single test:

```bash
.venv/bin/python -m pytest tests/unit/test_logging.py::test_redacts_bearer_header -x -q
```
