---
name: Replay Safety
description: Grades whether changes introducing external or paid side effects inside durable workflows persist results under stable keys with replay tests.
stages:
  - implement
  - review
output: classification
passingScore: 1
samplingRate: 100
labels:
  - value: pass
    score: 1
    description: No unkeyed external side effects introduced, or every new side effect is keyed and covered by a replay call-count test.
  - value: fail
    score: 0
    description: New external/paid/subprocess side effect lacks a stable idempotency key or replay verification test.
---
Evaluate the stage output and diff:

1. Did the change add or modify any call that costs money or acts outside the process (model call, checker, search API, subprocess, cloud launch) inside durable code?
2. If no, return `pass`.
3. If yes, verify that the call result is persisted under a deterministic, stable key before the run relies on it, skipped on replay when present, and tested by replaying and counting calls.

Return `pass` only when safe. Otherwise return `fail` and name the unkeyed call site.
