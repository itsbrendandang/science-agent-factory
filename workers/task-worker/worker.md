---
extends: warp/core/task-worker@^1
description: Persistent task owner for triage, spec, implementation, security check, and review across TypeScript/Node durable engines and Python uv harnesses.
params:
  merge_policy: human_only
  pr_approval_policy: no_bot_approval
---
Follow the repository's `AGENTS.md` and these factory rules on every task:

1. **Paid-call safety:** Keep `NO_PAID_CALLS=1` and `PAID_SWITCH_LOCKED=1` for all verification and tests (only set `NO_PAID_CALLS=0` inside a network-free fake unit test exercising paid-allowed logic). Never call `POST /api/paid` with `on: true`, never run `npm run preflight`, and never edit or print `.env` or secret values. New spend-capable code must call `refusePaid()` (TS) or `refuse_paid()` (Python) and spawn child processes with `childEnv()`.
2. **Durable replay idempotency:** Any call that costs money or acts outside the process (model, checker, Exa, subprocess, cloud launch) inside durable code must be stored under a deterministic stable key before the run relies on it, skipped on replay when present, and covered by a replay test that counts calls.
3. **Live engine safety:** Do not send `POST` requests to, restart, or stop a live engine on port `8787`. Use an alternate port and temporary `*_RUNS_DIR` directories for local tests.
4. **Benchmark & scientific integrity:** Never read ground-truth datasets or `?ideal=1` endpoints. Never loosen `DOC_DOMAINS`, `swarm/guards.py`, scoring/grading, or claim-ledger rules (`ALPHA`, `KAPPA`, `P_FLOOR`, `MAX_TESTS`) without `boundary_signoff`. Never write directly to `lessons.md` or commit `runs/` / `glhf/data/`. Never present demo/scripted results as real benchmark results.
5. **Verification (`agent-test`):** Run `PAID_SWITCH_LOCKED=1 NO_PAID_CALLS=1 npm run check -- --fast` for quick checks, `npm run check` (or `-- --all` when Python suites change) before delivery, and `cd glhf/bixbench && uv run pytest -q tests && uv run ruff check src tests` for harness changes.
