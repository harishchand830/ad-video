# Testing

What we test, and what we deliberately do not.

## The five kinds

| Kind | Location | Runs in | Asserts |
|---|---|---|---|
| **Unit** | `tests/unit/` | `make test` | invariants, gates, provenance, ranking math, cache keys, budget arithmetic |
| **Contract** | `tests/contract/` | `make test` | a connector parses a **recorded** fixture correctly |
| **Integration** | `tests/integration/` | `make test` | schema, tenancy, interleaving, vector queries on the Spanner emulator |
| **Prompt / golden** | `tests/unit/` | `make test` | output **shape, schema conformance and constraint satisfaction** |
| **Eval** | `eval/` | `make eval` | quality, across variants, over the frozen benchmark set |

`tests/` mirrors `src/` exactly. A new module gets a test module at the matching path.

## Unit

The bulk of the suite. Fast, no I/O. Every invariant in CLAUDE.md has at least one
**adversarial** test — the case that tries to violate it — not only a happy path. A gate
with 100% line coverage and no adversarial case is untested.

Phase 0 ships the structural ones:

- `test_config.py` — a missing setting raises; an empty string raises; an unreadable
  keyfile raises; `/health` reports names, not values.
- `test_secrets.py` — values cache; a missing secret raises rather than returning empty;
  the error carries the name and not the value.
- `test_logging.py` — N6, including that a sensitive *key* is masked whatever its value
  looks like, and that the rest of the line survives.
- `test_module_boundaries.py` — N8 and the four single-entry-point rules, by walking the
  AST of every module in `src/` so the rules hold for code not yet written.
- `test_repo_hygiene.py` — N6 at the repository level: no credential file is tracked, and
  `.env.example` carries names only.

## Contract

**CI never makes a live third-party call.** A connector test parses a fixture recorded
once from the real provider and committed under `tests/fixtures/`.

Re-recording is deliberate. When a provider changes its response shape, a contract test
fails, and we re-record on purpose — we never loosen the parser to make the test pass.

Fixtures are scrubbed of tokens, author handles and IDs before they are committed.

## Integration

Spanner emulator, marked `integration`. Covers what only a real schema can: key order,
interleaving, the tenancy filter actually applied by the repository base class, and vector
queries. These tests own N3, N4 and N5.

## Prompt / golden

Assert **shape**, never wording:

- the response validates against its schema in `llm/schemas.py`,
- required fields are present and the constraints hold (e.g. a 15s concept has three
  beats whose durations sum to 15; every product-locked shot carries a catalogue ref;
  every claim in the output joins back to a supplied evidence item),
- no fact appears that was not in the input evidence.

**Never assert exact model wording.** A test that breaks on a reworded sentence is noise,
and noise gets the suite turned off.

## Eval — `make eval`, not `make test`

Deliberately separate: a quality measure that depends on model output does not belong in a
gate that must be green on every commit.

- ~20 frozen campaign fixtures in `eval/benchmarks/`, across category, duration and brand
  thickness. Frozen means never edited — a changed brief is a new fixture.
- Variants: **A** priors-only, **B** context + priors, **C** hand-researched,
  **D** full pipeline.
- Machine scores plus **blind human pairwise** by two creative reviewers. Without named
  reviewers there is no ground truth and quality stays an opinion — that is a blocker,
  not a detail.
- F7, the kill test, runs through this harness: C against B, blind. If hand-researched
  stories do not beat priors-only stories, the ingestion pipeline does not get built.

## What we deliberately do not test

- **Exact model wording**, for the reason above.
- **Live third-party responses in CI.** Provider drift is caught by re-recording, and by
  the gateway's own error accounting in production — not by a flaky CI job.
- **Coverage as a target.** It is a signal. We do not add tests to move the number.
- **Framework internals.** We test our seam (the `Lane` protocol), not the orchestrator
  underneath it.

## Rules

- Nothing is skipped or xfailed without a linked issue.
- A task is never marked done with a failing or skipped test.
- A test that needs a credential is a design error: substitute the backend, as
  `tests/unit/test_secrets.py` does.
