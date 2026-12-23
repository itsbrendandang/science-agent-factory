# Factory Definition

[`factory.yaml`](../factory.yaml) is the root configuration for the Science & Agent Factory. It connects repositories, sets default execution settings, and declares the workflow blueprint.

## Schema Version

This repository uses schema version `0.2.0`, validated offline against the JSON Schemas under [`schemas/`](../schemas/) by [`scripts/validate.py`](../scripts/validate.py).

## Repositories

| Repository | Visibility | Checkout Behavior | Role |
| --- | --- | --- | --- |
| `itsbrendandang/agent-test` | Public | Default | Durable AI scientist swarm, board review, engine, and dashboard |
| `itsbrendandang/research-agent` | Private | `deferred: true` | Literature and analysis pipeline (prepared only when requested) |
| `itsbrendandang/digital-twin-sim` | Private | `deferred: true` | Digital twin simulation framework (prepared only when requested) |

Marking private repositories as `deferred: true` keeps this public repository free of private internals while allowing authorized environments to opt in.

## Defaults

- `workerDefaults`: `model: auto`, `runner: linux-science`
- `scorerDefaults`: `model: auto`, `runner: linux-science`

Secret values never appear in `factory.yaml` or any other file in this repository.

## Directory Layout

```text
factory.yaml                              # Root factory definition and blueprint
stages/*.md                               # Stage prompt files
workers/<name>/worker.md                  # Foreman and specialist worker prompts
skills/<name>/SKILL.md                    # Shared SKILL.md playbooks
runners/<name>.yaml                       # Execution environment definitions
automations/<name>/automation.md          # Event and schedule triggers
scorers/<slug>/scorer.md                  # Evaluation rubrics
benchmarks/<suite-slug>/suite.yaml        # Benchmark suite manifest
benchmarks/<suite-slug>/tasks/*.yaml      # Reproducible pinned tasks
schemas/*.schema.json                     # Draft 2020-12 JSON Schemas
scripts/validate.py                       # Offline schema + invariant validator
```
