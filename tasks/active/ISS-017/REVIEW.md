# Review

Status: **APPROVED — READY FOR HUMAN VERIFICATION**

An independent reviewer evaluated the implementation diff against baseline
`604187d`. The first pass found one concurrency CRITICAL and two MAJOR findings.
After remediation, a focused re-review found that a blocking PostgreSQL advisory
lock could deadlock the asyncio event loop. The lock acquisition was changed to
non-blocking polling with an async yield and reviewed again.

Final verdict: **READY**. No BLOCKER, CRITICAL, or MAJOR finding remains.

## Reviewer focus

1. Listener transaction recovery and external-send acknowledgement boundary.
2. Notification grouping across products and users.
3. PostgreSQL row-lock behavior for one-time tokens.
4. Frontend single-flight refresh under concurrent 401 responses.
5. Seed collision/idempotency and credential hygiene.
6. Documentation and implemented-contract alignment.

## Evidence

See `TESTS.md` and the branch diff from baseline `604187d`.

- Concurrent notifier delivery is covered with two real PostgreSQL sessions on
  the same asyncio event loop.
- Seed provisioning now rejects existing users whose role or active state has
  drifted from the fixed identity contract.
- Architecture documentation matches the four-column Match identity and the
  grouped notification-delivery identity.

## Operational boundary

Telegram send success and database acknowledgement cannot be committed atomically
across the two systems. A process crash in that narrow interval can cause an
at-least-once repeat delivery. Real Telegram delivery remains a human verification
step, not an automated review blocker.
