# Stage: Implement

Implement the scoped change cleanly while respecting repository rules.

- Re-read shared files right before editing them and keep edits minimal.
- Never read, print, log, or commit `.env` or secret values.
- Never run paid calls, never set `NO_PAID_CALLS=0` (except inside a network-free fake test that explicitly exercises paid-allowed logic), and never call `POST /api/paid` with `on: true`.
- Never write directly to `lessons.md` or commit run output folders (`runs/`, `glhf/data/`).
- For any durable workflow change that adds an external/paid/subprocess call, persist the result under a stable idempotency key and add a replay test that counts calls.
- Work on a feature branch rather than committing directly to `main`.
- Do not touch a live running engine on port `8787`; use an alternate port and temporary `*_RUNS_DIR` directories for local tests.
