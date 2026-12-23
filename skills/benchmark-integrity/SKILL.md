---
name: benchmark-integrity
description: Rules protecting benchmark ground truth, grading fairness, claim-ledger verdicts, and honest mock-vs-real labeling.
---
# Benchmark Integrity

1. Never read, download, or reference ground-truth datasets or ideal answers while building a solver, prompt, or run (including `?ideal=1` endpoints or raw answer files).
2. Keep benchmark agents off open web search; do not expand `DOC_DOMAINS`, loosen path/search limits, or weaken `swarm/guards.py`.
3. Do not edit grading/scoring code or claim-ledger rules (`ALPHA`, `KAPPA`, `P_FLOOR`, `MAX_TESTS`) without explicit `boundary_signoff` gate approval.
4. Process memory only queues lessons in `lessons.pending.md`; never run `approve` / `approve-all` or write directly to `lessons.md`.
5. Never report scripted/demo or mock-model results as real benchmark results. Label every reported result with what actually ran.
