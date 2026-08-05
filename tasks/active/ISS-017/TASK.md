# ISS-017: Full task review remediation

## Problem

`docs/FULL_TASK_REVIEW.md` records unresolved correctness, idempotency, notification, security, frontend-contract, test-gate, and durable-state findings across ISS-001–ISS-015. The current project can lose retries, send duplicate notifications, accept pathological rules, and report incomplete verification as success.

## Goal

Resolve every actionable finding in `docs/FULL_TASK_REVIEW.md` while preserving the explicitly deferred scope of ISS-013, ISS-014, and ISS-016.

## Acceptance criteria

- [x] Message matching is transactional and retryable; a downstream matching failure does not permanently claim the post.
- [x] One user receives at most one combined notification per channel/message even when multiple products match.
- [x] Photo messages use Telethon file delivery when media is available; transient sends retry three times with bounded exponential backoff; Forbidden clears the chat binding.
- [x] Matcher requires at least one include rule, loads products/rules without N+1 queries, and commits once per message.
- [x] Rules that normalize to an empty value are rejected by the API.
- [x] Telegram and invitation tokens are consumed atomically.
- [x] Production configuration rejects placeholder secrets; login rate limiting does not collapse all proxied users into one bucket.
- [x] A reproducible idempotent seed command provisions the configured fixed admin/member users without logging passwords.
- [x] Match history has deterministic ordering and its photo-field contract is documented consistently.
- [x] Frontend refreshes access tokens once on 401, exposes `/dashboard`, renders match-load errors, and uses the backend link-expiry contract.
- [x] Frontend lint and real frontend tests run; `just check` includes backend, listener, and frontend checks.
- [x] ISS-001/002/005/006/007/008 durable task state and project documentation match verified behavior.
- [x] Relevant backend, listener, frontend, migration, lint, typecheck, and build checks pass.
- [x] Independent review contains no BLOCKER or CRITICAL finding.

## In scope

- All actionable corrections and documentation reconciliation listed in `docs/FULL_TASK_REVIEW.md`.
- A new Alembic migration when schema changes are required.
- Focused regression tests for every behavior change.

## Out of scope

- Invitation-management UI (ISS-004 remains replaced by seed provisioning).
- Full user-management UI (ISS-014).
- TLS, backup/restore, production deployment, and full observability hardening (ISS-016).
- Public hosting or pushing to the remote repository.

## Constraints

- Preserve separate Match rows for distinct product matches; deduplicate notification delivery at user+message level.
- Do not put credentials or actual `.env` values in Git, logs, tests, or task artifacts.
- Do not add a production dependency without recording it and updating lock/requirements files.
- Keep external Telegram side effects outside database atomicity claims.

## Known risks

- Telegram send success and database acknowledgement cannot be made globally atomic; a process crash between them can still cause an at-least-once duplicate. The implementation must minimize and document this boundary.
- SQLite-style unit fixtures may not prove PostgreSQL row-lock and conflict behavior; PostgreSQL integration evidence is required where available.
- Frontend test dependencies may require registry access.

## Human verification

1. Link a Telegram account, let the access token expire, and confirm the page recovers without redirecting to login.
2. Send one photo post that matches two products owned by the same user and confirm one combined notification is received.
3. Stop matching midway with an injected failure, resend the same event, and confirm it is processed after recovery.
