# Automations

Automations live under [`automations/<name>/automation.md`](../automations/) and define event- or schedule-driven runs.

## Included Automations

### `pr-check` ([`automations/pr-check/automation.md`](../automations/pr-check/automation.md))
- **Target:** `stage: verify`
- **Triggers:** `github` `pull_request_opened` and `pull_request_synchronize`
- **Behavior:** Runs verification checks with paid calls locked off (`NO_PAID_CALLS=1`, `PAID_SWITCH_LOCKED=1`) and reports exact commands, outcomes, and any secret/marker/labeling issues.

### `weekly-health` ([`automations/weekly-health/automation.md`](../automations/weekly-health/automation.md))
- **Target:** `worker: foreman`
- **Trigger:** `schedule` `cron_fired` (`0 16 * * 1` UTC — every Monday at 16:00 UTC)
- **Behavior:** Runs a read-only `npm run check -- --fast` health check on `itsbrendandang/agent-test` and summarizes drift or pending approvals without making paid calls or editing `main`.
