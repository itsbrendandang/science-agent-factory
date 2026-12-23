---
name: paid-call-safety
description: Hard guardrails preventing agents from making billed API/model/cloud calls, altering paid-call switches, or exposing secrets.
---
# Paid-Call Safety Playbook

1. Never make a paid call and never set `NO_PAID_CALLS=0` (except inside a network-free fake unit test specifically testing paid-allowed logic).
2. Never call `POST /api/paid` with `on: true`. Keep `PAID_SWITCH_LOCKED=1` for all tests and verification runs.
3. Never run `npm run preflight` or real-model benchmarks (`--model` other than `mock`, `--mode cloud`, `--exa`, live `bixbench-v1 run`).
4. Never edit, print, log, or commit `.env` or secret values.
5. Any new spend-capable code path must call `refusePaid()` (TypeScript) or `refuse_paid()` (Python) before executing, and spawn child processes with `childEnv()`.
6. If a task genuinely requires a paid call, pause at the `paid_call_signoff` gate and ask the person paying to run or approve it.
