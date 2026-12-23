# Stage: Verify

Run verification with paid calls forced off and locked.

For `agent-test`:
1. Fast check: `PAID_SWITCH_LOCKED=1 NO_PAID_CALLS=1 npm run check -- --fast` (merge-conflict markers and type checks).
2. Full health check when code changed: `PAID_SWITCH_LOCKED=1 NO_PAID_CALLS=1 npm run check` (or `-- --all` if Python suites were touched).
3. For Python harness changes: `cd glhf/bixbench && uv run pytest -q tests && uv run ruff check src tests`.
4. Confirm `git status` and `git diff` contain no `.env`, keys, conflict markers, `runs/`, or benchmark data files.

For deferred repositories (`research-agent`, `digital-twin-sim`):
- Follow the repository's own test and lint instructions with paid/external credentials disabled unless explicitly approved.

Report exact commands executed, pass/fail status, and clearly label whether any run used scripted/mock models versus real models.
