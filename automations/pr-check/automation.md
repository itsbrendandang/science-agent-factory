---
displayName: Pull Request Verification
enabled: true
stage: verify
triggers:
  - provider: github
    event: pull_request_opened
  - provider: github
    event: pull_request_synchronize
---
Run the `verify` stage for the updated pull request with paid calls forced off (`NO_PAID_CALLS=1`, `PAID_SWITCH_LOCKED=1`). Report exact commands, pass/fail status, and any conflict markers, secret leaks, or mock-vs-real labeling issues.
