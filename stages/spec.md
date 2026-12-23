# Stage: Spec

Draft a short, plain-language technical specification and verification plan before implementation.

Include:
1. **Goal & Non-goals:** Exactly what will change and what will not.
2. **Affected files & contracts:** Note any shared files or public API/UI types that must remain stable (for example `engine/src/glhf/types.ts` in `agent-test`).
3. **Safety & replay analysis:**
   - Confirm no paid call is introduced without `refusePaid()` / `refuse_paid()` and `childEnv()`.
   - Confirm any side effect or external call inside a durable workflow is stored under a stable key and skipped on replay.
   - Confirm benchmark tasks never gain open web search or ground-truth access.
4. **Verification plan:** List the exact free/locked commands that will be run (for example `NO_PAID_CALLS=1 PAID_SWITCH_LOCKED=1 npm run check`).

Pause at `paid_call_signoff` or `boundary_signoff` if the applicable condition holds.
