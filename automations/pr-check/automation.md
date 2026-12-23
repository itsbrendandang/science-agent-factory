---
displayName: Pull Request Verification
enabled: true
worker: task-worker
triggers:
  - provider: github
    event: pull_request_opened
  - provider: github
    event: pull_request_synchronize
---
Run bounded verification for the updated pull request with paid calls forced off (`NO_PAID_CALLS=1`, `PAID_SWITCH_LOCKED=1`). Execute `npm run check -- --fast` (and `npm run check` or Python tests when relevant code changed). Report exact commands, pass/fail status, any conflict markers or secret leaks, and label mock vs. real runs honestly. Do not merge or self-approve.
