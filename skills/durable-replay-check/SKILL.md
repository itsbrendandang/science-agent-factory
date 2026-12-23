---
name: durable-replay-check
description: Checklist for ensuring external, billed, or subprocess side effects inside durable agent harnesses are idempotent under replay.
---
# Durable Replay Check

Durable replay re-executes workflow code and therefore repeats side effects unless they are persisted first.

1. Identify every call that costs money or acts outside the process (model calls, checkers, search APIs, subprocesses, cloud launches).
2. Store each call result under a deterministic, stable key before the run relies on it (for example: round, member, hash of the claim).
3. On replay, return the stored result and skip re-invoking the external call when the key already exists.
4. Add an automated test that replays the workflow twice and asserts the underlying external call count is 1.
