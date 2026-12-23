# Workers

Workers live under [`workers/<name>/worker.md`](../workers/) as YAML frontmatter followed by a Markdown system prompt. The directory name is the worker's canonical identity.

## Roster

| Worker | Role | File | Responsibilities |
| --- | --- | --- | --- |
| `foreman` | `foreman` | [`workers/foreman/worker.md`](../workers/foreman/worker.md) | Guides tasks through stages, enforces human gates, delivers final handoff |
| `scout` | `custom` | [`workers/scout/worker.md`](../workers/scout/worker.md) | Read-only triage: reads `AGENTS.md`, `README.md`, and affected files |
| `architect` | `custom` | [`workers/architect/worker.md`](../workers/architect/worker.md) | Drafts specs, contract notes, replay/safety analysis, and verification plans |
| `builder` | `custom` | [`workers/builder/worker.md`](../workers/builder/worker.md) | Implements minimal, tested diffs on feature branches |
| `verifier` | `custom` | [`workers/verifier/worker.md`](../workers/verifier/worker.md) | Runs checks and test suites with paid calls locked off |
| `reviewer` | `custom` | [`workers/reviewer/worker.md`](../workers/reviewer/worker.md) | Checks diff quality, replay keys, secret hygiene, and honest labeling |

## Invariants

- Exactly one worker (`foreman`) declares `workerRole: foreman`.
- `spawnableBy` is omitted because routing is controlled entirely by the blueprint graph in `factory.yaml`.
- Every worker inherits `workerDefaults` (`model: auto`, `runner: linux-science`) unless overridden.
