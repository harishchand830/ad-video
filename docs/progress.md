# Progress log

Append-only. Never edit or delete an earlier entry. Newest at the bottom.
One entry per working session or per merged feature.

Template:

```
## YYYY-MM-DD HH:MM IST — F<n> <short title>

**Did**
- ...

**Decisions**
- ... (link an ADR if a future engineer would otherwise have to guess)

**Blocked / asked for**
- ... (who was asked, when)

**Tests**
- N new tests. `make test` <green|red>. Coverage on <module> X%.

**Next**
- ...
```

---

## 2026-12-02 — F0 not started

Repo not yet scaffolded. Brief is in `BOOTSTRAP.md`, architecture in `docs/architecture.md`,
operating contract in `CLAUDE.md`. First task is Phase 0 and nothing else.

**Blocked / asked for**
- GCP service-account JSON for local dev, and confirmation of the production credential path.
- Spanner instance/database IDs and read access to the existing tables.
- Confirmation of which GCP services are enabled.
