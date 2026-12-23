# Science & Agent Factory

A **100% self-contained** declarative software factory tailored for my agent and science builds. It is plain YAML and Markdown with offline JSON Schema validation — run it with your own agent harness, CI, or any compatible runtime.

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

## Documentation

| Guide | Covers |
| --- | --- |
| [`docs/factory.md`](./docs/factory.md) | Factory definition, repositories, defaults, and directory layout |
| [`docs/blueprints.md`](./docs/blueprints.md) | Stages, transitions, and human gates (`paid_call_signoff`, `boundary_signoff`) |
| [`docs/workers.md`](./docs/workers.md) | Foreman and specialist worker roster |
| [`docs/runners.md`](./docs/runners.md) | `linux-science` container setup and locked paid-call defaults |
| [`docs/skills.md`](./docs/skills.md) | Shared `SKILL.md` playbooks and how to reuse them with any coding agent |
| [`docs/automations.md`](./docs/automations.md) | PR verification and weekly scheduled health check |
| [`docs/scorers.md`](./docs/scorers.md) | `Verification Honesty` and `Replay Safety` rubrics |
| [`docs/benchmarks.md`](./docs/benchmarks.md) | Pinned reproducible tasks under `benchmarks/agent-test-core/` |
| [`kalos-eval/`](./kalos-eval/README.md) | Standalone batch evaluation runner for `kalos-engine` (lifecycle + honesty checks) |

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

## Inspiration & License

Layout, component structure, and vendored JSON Schemas (`schemas/`) drew inspiration from the MIT-licensed [`open-factory-spec`](https://github.com/warpdotdev/open-factory-spec) (`v0.2.0`) and shared component patterns. Published under the [MIT License](./LICENSE).
