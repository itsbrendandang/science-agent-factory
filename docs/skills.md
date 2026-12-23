# Skills

Shared playbooks live under [`skills/<name>/SKILL.md`](../skills/) using the standard `SKILL.md` format (YAML frontmatter with `name` and `description`, followed by concise operational rules).

## Included Skills

| Skill | File | Summary |
| --- | --- | --- |
| `paid-call-safety` | [`skills/paid-call-safety/SKILL.md`](../skills/paid-call-safety/SKILL.md) | Keeps `NO_PAID_CALLS=1` and `PAID_SWITCH_LOCKED=1`, protects `.env`, and requires `refusePaid()` / `childEnv()` |
| `durable-replay-check` | [`skills/durable-replay-check/SKILL.md`](../skills/durable-replay-check/SKILL.md) | Requires deterministic idempotency keys and replay call-count tests for external side effects |
| `benchmark-integrity` | [`skills/benchmark-integrity/SKILL.md`](../skills/benchmark-integrity/SKILL.md) | Protects ground-truth isolation, grading/claim-ledger rules, `lessons.md` approval, and mock-vs-real labeling |

## Reuse With Any Coding Agent

Copy or symlink any skill directory into your target repo's skill folder:

```bash
# Example: share skills with another local repository
mkdir -p /path/to/repo/.agents/skills
cp -r skills/* /path/to/repo/.agents/skills/
```

Compatible with Antigravity, Claude Code (`.claude/skills/`), Codex, Cursor, or custom agent harnesses that read `SKILL.md`.
