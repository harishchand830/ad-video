# ADR-0001 — Application Default Credentials in deployed environments, keyfile locally only

- **Status:** accepted (pending explicit confirmation from Harish — see BOOTSTRAP §10)
- **Date:** 2026-12-02

## Context

The brief initially asked for a service-account JSON that mints an access token. That
works. It also puts a long-lived private key in a file, which is the single most common way
credentials leak — into a repo, a log, a backup, a laptop.

On Cloud Run it is unnecessary: an attached service account provides the same access
through Application Default Credentials, with no key to steal, rotate, or commit.

## Decision

- **Path A** — attached service account + ADC — in every deployed environment.
- **Path B** — a service-account JSON at `GOOGLE_APPLICATION_CREDENTIALS`, kept outside the
  repo — for local development only.
- `config.py` validates Path B loudly and never falls back to ADC silently when a keyfile
  path is set but unusable, because a silent fallback hides which identity is actually in use.

## Consequences

- No key rotation process is needed for production.
- Local development needs a key, so `.gitignore`, the `detect-secrets` hook and
  `tests/unit/test_repo_hygiene.py` exist to keep it out of the repo.
- If we later want Path B in production, that needs a key-rotation process and a new ADR
  superseding this one. It is a decision, not a default.
