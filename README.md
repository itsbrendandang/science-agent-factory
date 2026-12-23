# Science & Agent Factory

An [Open Factory Spec (`v0.2.0`)](https://github.com/warpdotdev/open-factory-spec) software factory extending Warp's reusable [`warp/core@^1`](https://github.com/warpdotdev/factory-components) blueprint for my agent and science builds:

- **`itsbrendandang/agent-test`** (primary, public) — durable AI scientist swarm (BixBench), board review, engine, and dashboard.
- **`itsbrendandang/research-agent`** (deferred, private) — literature and analysis pipeline (PaperQA + Nemotron Parse).
- **`itsbrendandang/digital-twin-sim`** (deferred, private) — digital twin simulation and training environment framework.

> **Note:** Private repositories (`research-agent`, `digital-twin-sim`) are marked `deferred: true` in [`factory.yaml`](./factory.yaml) so this public factory repo contains no private internals or secrets and only prepares those repos when explicitly requested in an authorized environment.

## How It Extends `warp/core@^1`

```mermaid
flowchart LR
  base["warp/core@^1<br/>(warpdotdev/factory-components)"] --> factory["factory.yaml<br/>blueprint.extends"]
  factory --> w1["workers/foreman<br/>extends warp/core/foreman@^1"]
  factory --> w2["workers/researcher<br/>extends warp/core/researcher@^1"]
  factory --> w3["workers/task-worker<br/>extends warp/core/task-worker@^1"]
  factory --> g1["gateOverrides:<br/>triage.paid_call_signoff<br/>spec.boundary_signoff"]
```

- Uses `warp/core@^1` for the core lifecycle (`research` → `work`: `triage`, `spec`, `implement`, `security-check`, `review`).
- Replaces all three core workers with local extensions (`workers/foreman`, `workers/researcher`, `workers/task-worker`) carrying my repository rules, `merge_policy: human_only`, `pr_approval_policy: no_bot_approval`, and `autonomy: relay_decisions`.
- Adds two custom human gates via `gateOverrides`:
  - `triage.paid_call_signoff`: pauses when work would invoke a real model, Exa search, cloud VM, or `preflight`.
  - `spec.boundary_signoff`: pauses when work modifies scoring/grading, claim-ledger rules (`ALPHA`, `KAPPA`, `P_FLOOR`, `MAX_TESTS`), `lessons.md` approval, or paid-call guards (`paid.ts` / `paid.py`).

## What's Inside

| Path | Purpose |
| --- | --- |
| `factory.yaml` | Extends `warp/core@^1`, maps local workers, attaches repos, adds `gateOverrides` |
| `workers/*/worker.md` | Local extensions of `warp/core/foreman@^1`, `researcher@^1`, and `task-worker@^1` |
| `skills/*/SKILL.md` | Shared guardrails (`paid-call-safety`, `durable-replay-check`, `benchmark-integrity`) |
| `runners/linux-science.yaml` | Linux sandbox with Node 22, Python 3.12 via `uv`, and paid calls locked off |
| `automations/*/automation.md` | PR verification trigger and scheduled weekly health check |
| `scorers/*/scorer.md` | LLM-as-a-judge rubrics (`Verification Honesty`, `Replay Safety`) |
| `benchmarks/agent-test-core/` | Pinned reproducible tasks for validating factory safety & replay discipline |
| `schemas/` | Vendored MIT-licensed JSON Schemas from `warpdotdev/open-factory-spec` (`v0.2.0`) |
| `scripts/validate.py` | Offline schema + cross-file invariant validator (also run in GitHub Actions) |

## Guardrails Baked In

1. **Paid-call safety:** `NO_PAID_CALLS=1` and `PAID_SWITCH_LOCKED=1` by default in runner setup and verification runs. Billed actions require the `paid_call_signoff` human gate.
2. **Durable replay idempotency:** External, billed, or subprocess calls inside durable workflows must be persisted under a stable key and tested by replaying and counting calls.
3. **Benchmark integrity:** No ground-truth leakage, no open web search in benchmark agents, no unauthorized changes to grading or claim-ledger rules, and honest labeling of mock/scripted vs. real model runs.

## Validate Locally

```bash
python3 -m pip install pyyaml jsonschema referencing
python3 scripts/validate.py
```

CI runs this validator automatically on every push and pull request via [`.github/workflows/validate-factory.yml`](./.github/workflows/validate-factory.yml).

## License

MIT — see [`LICENSE`](./LICENSE). The vendored schemas in `schemas/` are from [warpdotdev/open-factory-spec](https://github.com/warpdotdev/open-factory-spec) under the MIT License.
