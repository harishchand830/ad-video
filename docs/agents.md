# Research agent design

Written before F8/F9. The point of this document is that multi-agent systems rot at the
seams — state sharing, hand-off format and tool access — so those three are decided here
and not left to whichever framework we pick.

## 1. Orchestration lives behind our own interface

We define our own `Lane` protocol and a `ResearchOrchestrator` that runs lanes. Whatever
framework sits underneath is an implementation detail behind that seam.

```python
class Lane(Protocol):
    name: str
    mode: Literal["internal", "live", "hybrid"]

    async def run(self, ctx: CampaignContext, budget: Budget) -> list[EvidenceItem]: ...
```

**Why the seam.** The orchestration surface is moving: ADK's template workflow agents
(`ParallelAgent` / `SequentialAgent`) are documented as superseded by graph-based
workflows, while the graphs page describes the two as complementary. We do not want the
research layer coupled to whichever shape wins. Pin an exact framework version, record it
in an ADR, and keep the seam. See ADR-0002.

## 2. Parallel vs sequential

**Parallel — the six lanes.** They are genuinely independent: priors, competitor,
audience, creator, trend, context. Fan out with
`asyncio.gather(*lanes, return_exceptions=True)`. A lane that raises contributes no
evidence and a recorded failure on the research job; it does not fail the request. A
degraded pack is a result; a 500 is not.

**Sequential — everything after the fan-out**, because each step consumes the previous
step's output:

```
context → plan → [LANES IN PARALLEL] → evidence pack → insight
        → hypothesis → territories → storyboard → gates → rank
```

**Never parallel — the gates.** They are cheap and ordered, and a claim-gate rejection
makes the rest moot. Running them concurrently buys nothing and costs clarity about which
gate rejected.

## 3. Memory and state

- **No shared mutable state between parallel lanes.** Each lane receives an immutable
  `CampaignContext` and returns `list[EvidenceItem]`. It writes nothing another lane reads.
- **The evidence pack is the only hand-off.** Built once, after the fan-out, immutable
  thereafter.
- **Nothing is passed as free prose.** Every inter-stage hand-off is a typed object. A lane
  that returns a paragraph is a bug.
- **Persistence, not conversation.** Lanes do not share a chat history. Shared knowledge
  lives in `ext_*` and `research_cache`, addressed by key.
- **Conversation state** — regenerate, edit, "make it more X" — lives in
  `concept_feedback` keyed by `concept_id`, never in an in-memory session.

If the underlying framework offers a shared session dictionary, we do not use it for
lane-to-lane communication. Parallel branches run concurrently; reading a key another
branch is still writing is a race, and the ADK docs warn about exactly this.

## 4. Tool access, explicit per lane

The gateway holds the allowlist. A lane declares the tools it may use and the gateway
refuses anything else. **The agent never gets a general-purpose HTTP tool.**

| Lane | Tools | Budget (default) |
|---|---|---|
| priors | `priors.search` (internal only) | 0 external calls |
| competitor | `ext.retrieve`, `meta.ads_archive`, `bq.transparency` | 10 calls |
| audience | `ext.retrieve`, `youtube.comment_threads`, `reddit.search` | 15 calls |
| creator | `ext.retrieve`, `ig.business_discovery`, `youtube.videos` | 10 calls |
| trend | `bq.google_trends` | 3 queries |
| context | `weather.forecast`, `calendar.lookup` | 2 calls |

These budgets are provisional until the quota rows in `docs/external-apis.md` carry a
date. The binding constraint recorded on the board is not the YouTube unit budget
(10,000/day) but the **100 calls/day cap on `search.list`**: the audience and creator lanes
must reach their evidence through `commentThreads.list` and `videos.list`, which cost one
unit and are not capped that way, and treat a search call as scarce.

Every gateway call logs: lane, tool, params hash, latency, cost, cache hit/miss,
campaign id. The budget is enforced in the gateway, not by the caller's good manners.

## 5. Prompting

- Prompts are **files** in `llm/prompts/`, versioned, each with a header stating purpose,
  input, output schema and **refusals**. See `src/storyline/llm/prompts/README.md`.
- Every structure-producing prompt requests **structured output against a schema**. We
  never parse prose.
- Refusals are explicit. For the insight prompt: *"You may only use evidence items
  supplied in the input. You may not introduce a fact not present in them. If the evidence
  does not support an insight, return an empty list — do not invent one."*
- **Extraction and judgement prompts are separate files.** One pulls structure out of an
  ad; a different one evaluates a concept. Never combined.
- **The evaluator never sees the generator's reasoning**, only the finished concept —
  otherwise it grades the argument instead of the output.
- A prompt change that alters output shape is a breaking change: bump the version and run
  `make eval`.

## 6. Failure behaviour

| Failure | Behaviour |
|---|---|
| One lane raises | no evidence from it, failure recorded on the research job, request continues |
| All live lanes fail | pack degrades to priors-only; the response says so explicitly |
| Budget exhausted mid-lane | lane returns what it has, marked incomplete |
| Cache hit past `decays_at` | item included and marked stale; never silently treated as fresh |
| Gateway refuses a host | hard error on that lane — it is a bug in the lane, not a transient fault |

A pack that is thin says it is thin. Nothing in this system is allowed to present an
absence of evidence as evidence.
