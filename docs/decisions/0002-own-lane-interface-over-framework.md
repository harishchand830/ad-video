# ADR-0002 — Our own Lane protocol, with the agent framework behind the seam

- **Status:** accepted
- **Date:** 2026-12-02

## Context

The agent-orchestration surface is in flux. ADK documents its template workflow agents
(`ParallelAgent` / `SequentialAgent`) as superseded by graph-based workflows, while the
graphs documentation describes the two as complementary. Whichever shape wins, the research
layer must not have to be rewritten to follow it.

## Decision

Define our own `Lane` protocol and `ResearchOrchestrator`. Any framework sits underneath,
behind that interface. Pin an exact framework version when one is adopted, and record it in
its own ADR.

We do not use a framework's shared session dictionary for lane-to-lane communication: the
lanes run concurrently, and reading a key another branch is still writing is a race.

## Consequences

- A framework change touches one adapter, not six lanes.
- We test our seam, not framework internals.
- Slightly more code than using the framework's own workflow agents directly. That is the
  price of the seam and it is worth it.
