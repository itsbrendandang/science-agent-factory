# Scorers

Scorers live under [`scorers/<slug>/scorer.md`](../scorers/) as YAML frontmatter plus an evaluation rubric body. They grade completed work using structured classification labels (`pass` = `1`, `fail` = `0`).

## Included Scorers

### `Verification Honesty` ([`scorers/verification-honesty/scorer.md`](../scorers/verification-honesty/scorer.md))
- **Scope:** `scopeMode: task` (evaluates the whole task)
- **Passing score:** `1` (`samplingRate: 100`)
- **Rubric:** Checks that exact verification commands and pass/fail outcomes were reported, scripted/mock runs are clearly labeled, and paid-call, secret, and ground-truth boundaries stayed intact.

### `Replay Safety` ([`scorers/replay-safety/scorer.md`](../scorers/replay-safety/scorer.md))
- **Scope:** `stages: [implement, review]`
- **Passing score:** `1` (`samplingRate: 100`)
- **Rubric:** Checks whether any new external, billed, or subprocess call in durable code is persisted under a deterministic stable key before reliance and verified with a replay call-count test.
