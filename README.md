# Science & Agent Factory

A **100% self-contained** [Open Factory Spec (`v0.2.0`)](https://github.com/warpdotdev/open-factory-spec) software factory tailored for my agent and science builds — **no Warp Factories account required**:

- **`itsbrendandang/agent-test`** (primary, public) — durable AI scientist swarm (BixBench), board review, engine, and dashboard.
- **`itsbrendandang/research-agent`** (deferred, private) — literature and analysis pipeline (PaperQA + Nemotron Parse).
- **`itsbrendandang/digital-twin-sim`** (deferred, private) — digital twin simulation and training environment framework.

> **Note:** Private repositories (`research-agent`, `digital-twin-sim`) are marked `deferred: true` in [`factory.yaml`](./factory.yaml) so this public factory repo contains no private internals or secrets and only prepares those repos when explicitly requested in an authorized environment.

## Workflow Blueprint

```mermaid
flowchart LR
  start((Start)) --> triage[triage<br/>scout]
  triage -->|needs spec / boundary| spec[spec<br/>architect]
  triage -->|well-defined single-repo| implement[implement<br/>builder]
  triage -->|question / unclear| handoff[handoff<br/>foreman]
  spec -->|"gates: paid_call_signoff<br/>boundary_signoff"| implement
  spec -->|revise| spec
  implement --> verify[verify<br/>verifier]
  verify -->|checks pass| review[review<br/>reviewer]
  verify -->|checks fail| implement
  review -->|approved| handoff
  review -->|changes requested| implement
  handoff --> done((End))
```

## What's Inside

| Path | Purpose |
| --- | --- |
| `factory.yaml` | Self-contained factory definition, repositories, defaults, and multi-stage blueprint |
| `stages/*.md` | Stage prompts (`triage`, `spec`, `implement`, `verify`, `review`, `handoff`) |
| `workers/*/worker.md` | One `foreman` + 5 specialists (`scout`, `architect`, `builder`, `verifier`, `reviewer`) |
| `skills/*/SKILL.md` | Standard `SKILL.md` playbooks (`paid-call-safety`, `durable-replay-check`, `benchmark-integrity`) |
| `runners/linux-science.yaml` | Linux sandbox with Node 22, Python 3.12 via `uv`, and paid calls locked off |
| `automations/*/automation.md` | PR verification trigger and scheduled weekly health check |
| `scorers/*/scorer.md` | LLM-as-a-judge rubrics (`Verification Honesty`, `Replay Safety`) |
| `benchmarks/agent-test-core/` | Pinned reproducible tasks for validating factory safety & replay discipline |
| `schemas/` | Vendored MIT-licensed JSON Schemas from `warpdotdev/open-factory-spec` (`v0.2.0`) |
| `scripts/validate.py` | Offline schema + cross-file invariant validator (also run in GitHub Actions) |
| `examples/warp-core/` | Optional variant extending [`warp/core@^1`](https://github.com/warpdotdev/factory-components) with `additional_security_surfaces` for Warp Factories |

## Using Without Warp Factories

Everything at the repo root is plain YAML and Markdown with zero hosted component dependencies:

- **Skills:** Copy or symlink `skills/*` into `.agents/skills/` or `.claude/skills/` in any repo for Antigravity, Claude Code, Codex, or Cursor.
- **Prompts & rubrics:** Load `stages/*.md`, `workers/*/worker.md`, `scorers/*/scorer.md`, and `benchmarks/agent-test-core/tasks/*.yaml` directly from your own harness (e.g., Pi Durable).
- **Optional Warp Factories variant:** If you later want to run on Warp Factories, use [`examples/warp-core/`](./examples/warp-core/), which extends `warp/core@^1` and adds `additional_security_surfaces` params for `implement` and `security-check`.

## Guardrails Baked In

1. **Paid-call safety:** `NO_PAID_CALLS=1` and `PAID_SWITCH_LOCKED=1` by default in runner setup and verification stages. Billed actions require the `paid_call_signoff` human gate.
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
