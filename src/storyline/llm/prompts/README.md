# Prompts

Prompts are **files**, versioned, never inline strings (CLAUDE.md, §8.5 of BOOTSTRAP.md).

Naming: `<purpose>.v<n>.md` — e.g. `insight.v1.md`, `storyboard.v2.md`.

Every prompt file starts with a header stating:

1. **Purpose** — what this prompt is for.
2. **Input** — the typed object it receives.
3. **Output** — the schema in `llm/schemas.py` it must conform to.
4. **Refusals** — what it must never do. Example, for the insight prompt:
   *"You may only use evidence items supplied in the input. You may not introduce
   a fact not present in them. If the evidence does not support an insight,
   return an empty list — do not invent one."*

Rules:

- Extraction and judgement prompts are separate files. Never combined.
- The evaluator prompt receives the finished concept only — never the generator's reasoning.
- A prompt change that alters output shape is a breaking change: bump `v<n>` and run `make eval`.

First prompts land in F3.
