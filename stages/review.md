# Stage: Review

Perform an honest, evidence-first review of the diff and verification report.

Checklist:
1. **Scope:** Changes match the ask and approved spec with no unrelated edits.
2. **Paid-call & secret safety:** No `NO_PAID_CALLS=0` outside fake unit tests, no weakened `paid.ts`/`paid.py` checks, no secrets or `.env` references leaked.
3. **Replay safety:** Any new external/paid/subprocess call in durable code uses a stable key and has a replay test verifying call counts.
4. **Scientific & benchmark integrity:** No ground-truth access, no loosened `DOC_DOMAINS` or `swarm/guards.py`, no changes to scoring/grading or claim-ledger rules without explicit gate approval, and no mock/demo outputs presented as real benchmark results.
5. **Documentation honesty:** Claims in docs match what commands and files actually exist.

Return `approved` if all checks pass, or `changes_requested` with specific file/line actions.
