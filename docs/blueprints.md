# Blueprints

The blueprint in [`factory.yaml`](../factory.yaml) defines how tasks move across stages, transitions, and human approval gates. Every stage's prompt lives in its own Markdown file under [`stages/`](../stages/).

## Stages

| Stage | Worker | Prompt | Purpose |
| --- | --- | --- | --- |
| `triage` | `scout` | [`stages/triage.md`](../stages/triage.md) | Assess scope, affected repos, and protected boundaries |
| `spec` | `architect` | [`stages/spec.md`](../stages/spec.md) | Write a minimal technical spec, safety/replay analysis, and verification plan |
| `implement` | `builder` | [`stages/implement.md`](../stages/implement.md) | Implement scoped changes on a feature branch |
| `verify` | `verifier` | [`stages/verify.md`](../stages/verify.md) | Run checks with `NO_PAID_CALLS=1` and `PAID_SWITCH_LOCKED=1` |
| `review` | `reviewer` | [`stages/review.md`](../stages/review.md) | Audit scope, paid-call safety, replay idempotency, and benchmark integrity |
| `handoff` | `foreman` | [`stages/handoff.md`](../stages/handoff.md) | Report changes, exact commands run, and mock-vs-real run labels |

## Human Gates

Both gates live on the `spec` stage and pause execution until a person responds:

- **`paid_call_signoff`**: Opens when work would invoke a real model, Exa search, cloud VM, `npm run preflight`, or any billed external call. Valid answers: `approved` (owner runs/approves) or `mock_only` (keep `NO_PAID_CALLS=1`).
- **`boundary_signoff`**: Opens when a change touches scoring/grading, claim-ledger rules (`ALPHA`, `KAPPA`, `P_FLOOR`, `MAX_TESTS`), memory approval (`lessons.md`), or paid-call guards (`paid.ts` / `paid.py`). Valid answers: `approved` or `revise`.

## Transitions

- `triage` routes to `spec` for multi-repo or boundary-crossing work, `implement` for clear single-repo changes, or `handoff` for questions/unclear asks.
- `spec` loops on `revise` and advances to `implement` once approved.
- `verify` returns to `implement` on failing checks and advances to `review` once clean.
- `review` returns to `implement` on `changes_requested` and advances to `handoff` on `approved`.
- `handoff` ends the run (`to: end`).
