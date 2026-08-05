# Plan

## Current behavior

- The listener commits `post_cache` before matching and commits individual matches inside the product loop.
- Notification delivery sends one text message per Match, has no retry classification, and ignores photo media.
- A product without include rules can match; products and rules are loaded with N+1 queries.
- Raw non-empty rule text can normalize to an empty string.
- One-time invitation and Telegram-link tokens use read-then-write consumption.
- Production-sensitive backend settings accept placeholder defaults.
- Frontend 401 responses are terminal, link expiry fields disagree, dashboard/tests/ESLint config are missing, and match-load failures are hidden.
- Canonical `just check` omits listener verification and accepts a frontend no-op test.

## Verified root cause

The initial implementation delivered vertical slices independently, but transaction boundaries, cross-service API contracts, and the repository-wide verification gate were not reconciled after ISS-009–ISS-015 code was added. Several tests validate the implementation’s current behavior rather than the task acceptance contract.

## Proposed behavior

### Batch 1 — Listener integrity and delivery

1. Make cache claim and Match inserts part of one database transaction; remove commits from helpers.
2. On matching failure, roll back the claim. On a duplicate event, attempt outstanding notifications instead of returning without recovery.
3. Eager-load product rules in one query, require at least one include match, and commit once per event.
4. Group unnotified Matches by user+channel+message, send one combined product notification, and mark the group notified together.
5. Use `send_file` when event media is available, otherwise `send_message`; retry transient failures three times with injected sleep; clear chat binding on Telethon Forbidden.
6. Make listener startup cleanup safe after either client starts and support the documented session-path contract consistently.

### Batch 2 — Backend integrity and contracts

1. Normalize RuleCreate values in a Pydantic validator and reject empty canonical results.
2. Lock invitation and Telegram-link token rows during consumption and add focused reuse/concurrency-oriented tests.
3. Add explicit application environment validation that rejects placeholder secrets in production.
4. Key login throttling by normalized account identity plus client address, avoiding a single shared proxy bucket.
5. Return an absolute `expires_at` Telegram-link value and align the frontend type.
6. Add deterministic secondary Match ordering. Keep `photo_file_id` as the explicit Telegram media-reference contract and update stale photo-URL documentation.
7. Add an idempotent `scripts/seed.py` and `just seed`, driven only by environment variables.

### Batch 3 — Frontend and repository gates

1. Add a single-flight `/auth/refresh` flow with one retry and recursion protection.
2. Add a dashboard route/page using existing product and match APIs.
3. Surface Match-page load errors with retry feedback.
4. Add ESLint flat configuration and Vitest/Testing Library coverage for API refresh, link expiry, dashboard routing, and error state.
5. Include listener lint/typecheck/tests and real frontend tests in `just check`.

### Batch 4 — Migration, documentation, and closure

1. Add only schema migration changes proven necessary by implementation; preserve product-specific Match uniqueness because distinct match history is intentional.
2. Document notification-level deduplication separately from Match identity.
3. Reconcile task states, TESTS/HANDOFF/REVIEW files, `docs/TASKS.md`, architecture, product spec, and current state.
4. Run the full verification matrix, perform an independent review, and leave merge/push to the human.

## Alternatives considered

- Restore three-column Match uniqueness: rejected because it discards which distinct products matched one post.
- Add a new notification-deliveries table immediately: deferred because grouping existing unnotified Match rows satisfies the current two-user MVP with a smaller migration surface. The unavoidable external-send/database-ack crash window will be documented.
- Implement an in-memory rule cache: rejected for now because eager loading removes N+1 queries without refresh invalidation complexity.
- Invent a public photo URL from Telegram identifiers: rejected because the stored MTProto identifier is not a stable public URL.

## Affected files

| Area | Files |
|---|---|
| Listener pipeline | `listener/message_handler.py`, `matcher.py`, `notifier.py`, `main.py`, `config.py`, models and tests |
| Backend integrity | config, auth, products, Telegram internal/me, matches schemas/API and tests |
| Provisioning | `scripts/seed.py`, `.env.example`, `justfile`, tests/docs |
| Frontend | API client/types, routes/pages, ESLint/Vitest config, package lock, tests |
| Durable state | migrations as needed, task workspaces, architecture/spec/current-state docs |

## Risks

- External Telegram delivery remains at-least-once at the send/ack crash boundary.
- Row-lock tests need a PostgreSQL-backed run for production-level evidence.
- Adding frontend test tooling changes the npm lockfile and CI install surface.
- Combining notifications changes message formatting and requires explicit regression tests.

## Test matrix

| Scenario | Expected result | Level |
|---|---|---|
| Matcher raises after cache insert | transaction rolls back; retry processes message | listener integration |
| Same post event arrives twice | no duplicate Match rows; pending notification retried | listener integration |
| Two products for one user match | two history rows, one combined send | listener unit/integration |
| Photo media present | `send_file` used with caption | listener unit |
| Transient send fails twice | third attempt succeeds and group is acknowledged | listener unit |
| Forbidden send | chat binding cleared, matches remain unnotified | listener unit |
| No include rules | product does not match | listener unit |
| punctuation-only rule | API returns 422 | backend API |
| reused one-time token | exactly one request succeeds | backend integration |
| production placeholder secret | settings construction fails | backend unit |
| tied Match timestamps | stable deterministic response order | backend API |
| expired access cookie | one refresh and original request retry | frontend unit |
| failed history request | visible error and retry control | frontend component |
| canonical check | backend/listener/frontend gates all execute | repository |

## Implementation order

1. Add failing listener tests for transaction, rule semantics, grouped notification, retry, Forbidden, photo, startup cleanup, and session configuration.
2. Implement Batch 1 and run listener tests.
3. Add failing backend tests for normalized rules, token locking behavior, production settings, proxy-safe rate keys, expiry contract, ordering, and seed idempotency.
4. Implement Batch 2 and run backend/migration checks.
5. Add frontend test tooling and failing tests, then implement Batch 3 and run frontend lint/test/typecheck/build.
6. Run `just check`, update Batch 4 documentation and durable task state, then request independent review.

## Verified facts

- Baseline commit is `604187d`; work continues on `feat/full-task-review-fixes`.
- `.env`, dependency folders, build output, caches, sessions, and TypeScript build-info are ignored.
- Backend baseline is 90 passed/1 failed; listener baseline is 51 passed; frontend typecheck/build pass; frontend lint fails.
- Alembic revisions are linear and the current head intentionally uses product-specific Match uniqueness.

## Assumptions

- The product requirement is one notification per user per Telegram post, not one Match history row per post.
- A combined notification may list multiple matched product names.
- `APP_ENV=development` is the local default; production deployments must explicitly use `APP_ENV=production` and non-placeholder secrets.

## Open questions

- None blocking. The human must approve this plan before production-code changes.
