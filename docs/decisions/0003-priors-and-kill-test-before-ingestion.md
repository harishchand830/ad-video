# ADR-0003 — Ship the cited priors library and run the kill test before building ingestion

- **Status:** accepted
- **Date:** 2026-12-02

## Context

The expensive part of this system is the ingestion pipeline: connectors, rights store,
dedupe, multimodal extraction, longevity re-checks, vector indexing. It is also the part
whose value is least certain — we do not yet know whether researched stories beat stories
written from context plus published effectiveness research.

## Decision

1. **F2 before any connector.** The `creative_priors` library, every row carrying its
   statement, effect size, population, sample size, source URL, publication date and
   limitations, plus ~20 frozen benchmark fixtures.
2. **F7, the kill test, before F8.** Hand-collect research for five benchmark campaigns —
   a human, a browser, a spreadsheet, no pipeline — and run that variant against the
   priors-only variant, blind, with two marketers.
3. If hand-researched does not beat priors-only, **we do not build the ingestion
   pipeline.** We ship the priors product and reinvest the quarter.

## Consequences

- Release 1 is explainable on day one: every rationale cites a study.
- We find out in a fortnight rather than a quarter.
- The kill test needs two named creative reviewers. Without them there is no ground truth,
  and that is a blocker rather than a detail.
