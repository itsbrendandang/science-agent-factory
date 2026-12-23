---
displayName: Weekly Health Check
enabled: true
worker: foreman
triggers:
  - provider: schedule
    event: cron_fired
    schedule:
      name: weekly-monday-utc
      cron: "0 16 * * 1"
---
Run a read-only weekly health check on `itsbrendandang/agent-test` with `NO_PAID_CALLS=1` and `PAID_SWITCH_LOCKED=1`. Execute `npm run check -- --fast`, summarize any drift or failing checks, and note any pending human approvals without making paid calls or modifying `main`.
