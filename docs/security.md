# Security

## 1. Secrets

```
env  →  secret NAMES + project id + region        (safe to commit as .env.example)
GCP  →  secret VALUES, fetched at startup, cached in memory, never written to disk
```

- `config.py` is the only module that reads an environment variable.
- `secrets.py` is the only module that talks to Secret Manager.
- Values are fetched once at startup (`SecretStore.prefetch`), cached in memory for the
  life of the process, and never re-read per request.
- A missing or empty secret raises `SecretMissingError`, which carries the secret **name**
  and never the value or the provider's error text. It never resolves to `""`.
- `config.py` fails loudly if a required setting is missing or empty. There is no silent
  default anywhere in it.

Secret names, created in Secret Manager, referenced from env:

`meta-ad-library-token`, `youtube-api-key`, `instagram-graph-token`,
`reddit-client-secret`, plus `vertex-sa` only if Path B is chosen for production, plus a
scraper vendor token only if that decision is taken.

## 2. Credential paths

**Path A — attached service account + ADC. Preferred, and the default in every deployed
environment.** No key file exists, so there is no key to leak, rotate or commit.

**Path B — a service-account JSON, local development only.** Enforced in code:

- The file lives outside the repo; its path comes from `GOOGLE_APPLICATION_CREDENTIALS`.
- `config.py` validates at startup that the path exists and is readable, and raises
  otherwise. It never falls back to ADC silently.
- `.gitignore` and a `detect-secrets` pre-commit hook cover `*service-account*.json`,
  `*credentials*.json`, `*-key.json`, `*.pem`, `*.p12` and `.env`.
  `tests/unit/test_repo_hygiene.py` asserts that nothing matching those patterns is tracked.
- The loaded credential object is never logged, serialised, or placed in an error message.

Using Path B in production would require key rotation and an explicit decision recorded in
`docs/decisions/`. See ADR-0001.

## 3. Log redaction

`logging.py` installs `RedactingFilter` on the one root handler. It masks:

- `key=value` forms where the key contains token / secret / password / api_key /
  private_key / credential,
- `Authorization: Bearer <...>`,
- any PEM `PRIVATE KEY` block,
- and any structured `fields` entry whose **key** marks it sensitive, whatever the value
  looks like.

Redaction is in the filter, not at the call site, because the call site is exactly what
gets forgotten. `tests/unit/test_logging.py` is the proof, including a case that asserts
the surrounding message survives — a filter that destroys the log line gets turned off.

## 4. Tenancy

- `repositories/base.py` takes `brand_id` in its constructor and injects it into every
  query. A repository method that accepts a caller-supplied `brand_id` is a bug (N4).
- Brand-owned tables carry `brand_id` as the leading key column, so tenancy holds by key
  and not only by filter.
- `ext_*` tables carry no `brand_id` (N3) and are never joined to a brand-owned table in a
  way that attributes an external artifact to a brand.

## 5. Data rights

Every `ext_*` row carries:

- `rights_class` — `analysis_only` or `showable`, NOT NULL.
- `retention_until` — NOT NULL.

A row marked `analysis_only` may inform a concept but **must never reach a
customer-facing response**, in whole or in excerpt. This is a tested invariant, not a
guideline. Rights class survives extraction: a derived row inherits the source row's class.

## 6. PII

Audience-voice text (YouTube comments, Reddit posts) is mined for *structure* — phrasing
patterns, stated needs, objections. We store the extracted fields plus a hash of the
source text, not the verbatim text, wherever the extraction does not require it. No
author handle, no author ID and no profile URL is stored.

## 7. Deletion

A brand deletion removes **every** brand-scoped row: brand, products, product attributes,
campaigns, research jobs, evidence items, concepts, beats, concept evidence, feedback and
creative memory. Because brand-owned tables interleave under `brands`, the cascade is
structural rather than a list of DELETE statements to keep in sync.

`ext_*` is unaffected by design. It holds external artifacts that were never brand-owned
and carry no `brand_id`, so there is nothing of that brand's in them to delete. This is
written down here precisely so it is not mistaken for an incomplete deletion.

Retention of `ext_*` rows is governed by `retention_until`, independently of any brand.

## 8. Egress

Every third-party call goes through `research/gateway.py` (N8): allowlisted host, rate
limited, budgeted, logged to `gateway_calls` with lane, tool, params hash, latency, cost
and cache outcome. No other module may import an HTTP client — enforced by a ruff
banned-api rule and by `tests/unit/test_module_boundaries.py`. An agent never receives a
general-purpose HTTP tool.
