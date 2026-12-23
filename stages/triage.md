# Stage: Triage

Research and assess the incoming request before any edits are made.

1. Identify which repositories are affected:
   - `itsbrendandang/agent-test` (durable AI scientist swarm, board review, engine, dashboard)
   - `itsbrendandang/research-agent` (literature/analysis pipeline — deferred, opt in only when needed)
   - `itsbrendandang/digital-twin-sim` (digital twin simulation framework — deferred, opt in only when needed)
2. Read the target repository's `AGENTS.md` (if present) and `README.md` to confirm local rules and commands.
3. Check whether the request touches any protected boundary:
   - Paid calls (`NO_PAID_CALLS`, `PAID_SWITCH_LOCKED`, `paid.ts`, `paid.py`, `POST /api/paid`, `preflight`, real models, Exa search, cloud VMs)
   - Durable replay / idempotency keys for external side effects
   - Scoring / grading or ground-truth files
   - Claim-ledger rules (`ALPHA`, `KAPPA`, `P_FLOOR`, `MAX_TESTS`)
   - Memory approval (`lessons.md` vs `lessons.pending.md`)
   - Shared configuration files edited by multiple people/agents
4. Decide the route:
   - Route to `spec` if a spec was requested, if multiple repositories are involved, or if any protected boundary is touched.
   - Route to `implement` for well-defined, single-repository changes outside protected boundaries.
   - Route to `handoff` for simple questions or unclear requests.
