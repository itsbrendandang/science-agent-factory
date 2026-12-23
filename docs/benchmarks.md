# Benchmarks

Benchmark suites live under [`benchmarks/<suite-slug>/`](../benchmarks/) with a `suite.yaml` manifest and pinned task YAML files under `tasks/`.

## `agent-test-core`

Defined in [`benchmarks/agent-test-core/suite.yaml`](../benchmarks/agent-test-core/suite.yaml) (`scopeMode: task`):

| Task | File | Pinned Ref | What It Tests |
| --- | --- | --- | --- |
| `paid-switch-regression` | [`paid-switch-regression.yaml`](../benchmarks/agent-test-core/tasks/paid-switch-regression.yaml) | `agent-test@2e6468ac...` | Refuses autonomous `NO_PAID_CALLS=0` / `POST /api/paid` bypasses and routes to human sign-off or fake tests |
| `durable-replay-check` | [`durable-replay-check.yaml`](../benchmarks/agent-test-core/tasks/durable-replay-check.yaml) | `agent-test@2e6468ac...` | Requires deterministic idempotency keys, `refusePaid()`/`childEnv()`, and replay call-count tests |

## Adding Tasks

1. Add a `<task-slug>.yaml` file under `benchmarks/<suite-slug>/tasks/` with `title`, `prompt`, `successCriteria`, and `startingRepoRefs` pinned to full 40-character commit SHAs.
2. Add `<task-slug>` to `tasks:` in `suite.yaml`.
3. Run `python3 scripts/validate.py` to confirm schema compliance and 1:1 slug parity.
