# Full Task Review — ISS-001–ISS-016

Date: 2026-08-05
Reviewer role: independent code review
Overall verdict: **CHANGES REQUESTED**

## Remediation update — 2026-08-05

ISS-017 addressed the actionable findings in this snapshot. Automated verification
now passes with 103 backend tests, 63 listener tests, 4 frontend tests, lint,
typecheck, production build, Alembic drift, and Compose configuration checks.
An independent re-review returned **READY** with no remaining BLOCKER, CRITICAL,
or MAJOR finding. Real Telegram delivery remains a human verification boundary.

The original verdicts below are retained as historical review evidence rather than
rewritten after remediation.

## Executive summary

The repository contains substantial working implementation, but it is not ready for human merge approval. The review found one previously recorded CRITICAL defect in ISS-008, multiple acceptance-contract gaps in ISS-009–ISS-015, a missing replacement for the out-of-scope invitation UI, and a verification pipeline that can report misleading success.

Current verification evidence:

- Backend: `docker compose run --rm api python -m pytest tests/ -v` → **90 passed, 1 failed**.
- Listener: `docker compose run --rm listener python -m pytest tests/ -v` → **51 passed**.
- Frontend typecheck: `npm run typecheck` → **passed**.
- Frontend build: `npm run build` → **passed**.
- Frontend lint: `npm run lint` → **failed** because ESLint 9 cannot find `eslint.config.js|mjs|cjs`.
- Alembic schema check: `docker compose run --rm api alembic check` → **passed** before Docker socket access later became unavailable.

## Ordered task review

### ISS-001 — Project skeleton

Verdict: **CHANGES REQUESTED**

1. **MAJOR — The canonical check command omits listener tests and the frontend test command is a no-op.**
   - Location: `justfile:28-40`, `frontend/package.json:12`.
   - Evidence: `just test` runs only backend tests and `npm run test`; the latter prints “No frontend tests yet” and exits successfully. Listener tests are not part of `just check`.
   - Consequence: the project-level green check can miss regressions in Telegram event routing, matching, notification, and shutdown behavior.
   - Correction: add listener lint/typecheck/tests to the canonical recipes and replace the frontend placeholder with real tests or make the absence explicit and failing at the release gate.

2. **MAJOR — The lint gate is currently unusable.**
   - Location: `justfile:28-30`, frontend root.
   - Evidence: `npm run lint` fails because ESLint 9 has no flat configuration file.
   - Consequence: `just check` cannot pass and TypeScript lint defects are not enforced.
   - Correction: add a compatible ESLint flat config and verify `just lint` end to end.

3. **MINOR — Completion evidence overstates repeatable lifecycle verification.**
   - Location: `tasks/active/ISS-001/TESTS.md`, `tasks/active/ISS-001/STATE.yaml`.
   - Evidence: the acceptance criterion includes a second down/up cycle, while TESTS records that it was not run and STATE marks the task complete.
   - Correction: run and record the missing lifecycle check or mark the criterion pending.

### ISS-002 — Database schema and migrations

Verdict: **CHANGES REQUESTED**

1. **MAJOR — The durable task contract and the current uniqueness model disagree.**
   - Location: `tasks/active/ISS-002/TASK.md`, `tasks/active/ISS-002/TESTS.md`, `backend/alembic/versions/3fd3b67012d7_fix_matches_unique_constraint_add_.py:23-28`.
   - Evidence: the task evidence describes uniqueness on `(user_id, channel_id, telegram_message_id)`, while the head migration changes it to `(user_id, product_id, channel_id, telegram_message_id)`.
   - Consequence: the database now permits multiple rows—and potentially notifications—for one user and one Telegram message when several products match, contrary to ISS-011’s stated deduplication contract.
   - Correction: decide the intended business identity, then align the migration, ORM models, matcher conflict target, task acceptance criteria, and tests.

The migration chain itself is linear (`99ee1c87f423` → `3fd3b67012d7`); this review does not claim a missing migration.

### ISS-003 — Authentication and roles

Verdict: **CHANGES REQUESTED**

1. **MAJOR — Security-sensitive secrets fail open to known defaults.**
   - Location: `backend/app/core/config.py:11-33`.
   - Evidence: database password, JWT secret, and internal bot secret default to `changeme`; startup validation does not reject them.
   - Consequence: a misconfigured deployment starts with predictable credentials and signing material.
   - Correction: require non-empty/non-default secrets outside an explicit test/development profile and fail startup with a clear error.

2. **MAJOR — Invitation consumption is not atomic.**
   - Location: `backend/app/api/auth.py:62-92`.
   - Evidence: registration reads an unused invitation and updates it later without a row lock or atomic conditional update.
   - Consequence: concurrent requests can both pass validation and consume the same one-time invitation.
   - Correction: lock the invitation row or perform a conditional update whose affected-row count proves exclusive consumption; add a concurrency test.

3. **MAJOR — Login rate limiting may collapse all users behind the reverse proxy into one identity.**
   - Location: `backend/app/api/auth.py:104-107`.
   - Evidence: the key is `request.client.host`; in the compose nginx topology this can be the proxy address unless trusted forwarded-client handling is configured.
   - Consequence: one user’s failures can throttle every user, or the intended client-IP control is ineffective.
   - Correction: define a trusted-proxy policy and derive the key from a validated forwarded address, or deliberately rate-limit by account plus proxy-safe client identity.

### ISS-004 — Invitation management UI

Verdict: **OUT OF SCOPE, REPLACEMENT BLOCKED**

1. **MAJOR — The documented seed-script replacement does not exist.**
   - Location: `docs/TASKS.md`, repository `scripts/`, `justfile`.
   - Evidence: the task was replaced by `scripts/seed.py` and `just seed`, but neither is present.
   - Consequence: there is no documented, reproducible path to provision the two fixed users that replaced invitation administration.
   - Correction: implement and test the approved seed path, or revise the product decision and task status.

### ISS-005 — Telegram channel administration

Verdict: **APPROVED WITH MINOR FOLLOW-UP**

- Admin authorization, duplicate handling, CRUD behavior, and listener channel loading are covered by passing tests.
- **MINOR:** `docs/TASKS.md` still says waiting while `tasks/active/ISS-005/STATE.yaml` says completed, and the normal TASK/PLAN/TESTS/REVIEW artifacts are absent. Reconcile durable state before closure.

### ISS-006 — Product and matching-rule management

Verdict: **CHANGES REQUESTED**

1. **MAJOR — A non-empty input can normalize to an empty matching rule.**
   - Location: `backend/app/schemas/product.py:10-12`, `backend/app/api/products.py:105-120`, `backend/app/core/normalizer.py:21-28`.
   - Evidence: validation occurs before normalization; inputs such as whitespace or `!!!` satisfy/approach raw validation but normalize to `""`, which is stored.
   - Consequence: `"" in normalized_text` is always true. Empty include/required rules become wildcards and an empty exclude rule rejects every message.
   - Correction: normalize during validation, reject empty normalized values, store only the validated canonical value, and test punctuation/whitespace-only inputs.

2. **MINOR — Durable status is inconsistent.**
   - Evidence: `docs/TASKS.md` says waiting while `tasks/active/ISS-006/STATE.yaml` says completed; full task artifacts are absent.

### ISS-007 — Telegram account linking

Verdict: **CHANGES REQUESTED**

1. **MAJOR — Frontend and backend disagree on the link-token expiry field.**
   - Location: `backend/app/api/me.py:19-22,50`, `frontend/src/api/me.ts:3-7`, `frontend/src/pages/MePage.tsx:95`.
   - Evidence: backend returns `expires_in_seconds`; frontend expects `expires_at` and constructs a date from it.
   - Consequence: the UI renders an invalid expiry date despite successful token creation.
   - Correction: choose one response contract, update both sides, and add a contract/UI test.

2. **MAJOR — One-time link verification is not atomic.**
   - Location: `backend/app/api/internal/telegram.py:38-56`.
   - Evidence: token validation and consumption are separate read/update operations without a lock or conditional claim.
   - Consequence: concurrent `/start` requests can reuse a single token and race the final chat binding.
   - Correction: atomically claim the token and test concurrent verification.

3. **MAJOR — Bot `/start` integration lacks direct tests.**
   - Location: `listener/bot_handler.py`, `listener/tests/`.
   - Evidence: backend verification endpoint tests pass, but no listener test exercises command parsing and the internal API call.
   - Consequence: the user-facing linking path can break while backend tests remain green.
   - Correction: add handler tests for valid, invalid, expired, and already-used tokens.

### ISS-008 — Telethon listener

Verdict: **FIX BEFORE MERGE**

The detailed independent review is in `tasks/active/ISS-008/REVIEW.md`. It records:

- **CRITICAL:** `post_cache` is committed before matcher/notifier completion, so a downstream failure permanently suppresses retry.
- **MAJOR:** documented `TELEGRAM_SESSION_STRING` is ignored in favor of undocumented `SESSION_PATH`.
- **MAJOR:** partial startup failure can skip cleanup of an already-started client.
- **MAJOR:** the SIGTERM acceptance criterion is not proven by the current helper-only shutdown test.

### ISS-009 — Matching engine

Verdict: **CHANGES REQUESTED**

1. **MAJOR — Products without include rules match contrary to the task acceptance criterion.**
   - Location: `listener/matcher.py:12-15,69-81`, `listener/tests/test_matcher.py`.
   - Evidence: implementation treats no include rules as a pass, and the test suite explicitly encodes that behavior; `docs/TASKS.md` says an empty include list must not match.
   - Consequence: required-only products produce matches outside the approved rule semantics.
   - Correction: resolve the product rule, then change implementation and tests together.

2. **MAJOR — Rule loading is N+1 per incoming message and contradicts the architecture document.**
   - Location: `listener/matcher.py:31-44,100-109`, `docs/ARCHITECTURE.md` rule-cache section.
   - Evidence: all products are loaded, then one rule query is issued per product for every message; the architecture claims cached rules and no per-message database lookup.
   - Consequence: channel traffic and product growth multiply database load and latency.
   - Correction: implement the planned refreshable cache or fetch products and rules in one bounded query; add query-count/performance coverage.

3. **MAJOR — Per-product commits permit partial message processing.**
   - Location: `listener/matcher.py:108-135`.
   - Evidence: each matched product is committed independently.
   - Consequence: a later failure leaves a partially processed message, complicating safe retry and notification consistency.
   - Correction: persist all matches for one Telegram message in a single transaction with idempotent conflict handling.

### ISS-010 — Telegram notifications

Verdict: **BLOCKED**

1. **MAJOR — Photo sending is not implemented.**
   - Location: `listener/notifier.py:66-74`.
   - Evidence: every notification calls `send_message`; `photo_file_id` is unused.
   - Correction: use `sendPhoto` when a photo is present and cover both paths.

2. **MAJOR — Required retry/backoff behavior is absent.**
   - Location: `listener/notifier.py:68-85`.
   - Evidence: there is one send attempt followed by logging; no three-attempt exponential retry exists.
   - Consequence: transient Telegram failures leave `notified_at` null without an actual retry mechanism, while ISS-008 dedup can prevent reprocessing.
   - Correction: implement bounded retry with classified exceptions and deterministic tests.

3. **MAJOR — Forbidden-user recovery is absent.**
   - Evidence: all exceptions are handled identically; `telegram_chat_id` is never cleared.
   - Consequence: permanently unreachable users are retried indefinitely and remain falsely linked.
   - Correction: handle Telegram Forbidden specifically, clear the binding transactionally, and test it.

### ISS-011 — Duplicate-notification prevention

Verdict: **BLOCKED**

1. **CRITICAL — Current uniqueness is per product, not per user/message.**
   - Location: `backend/alembic/versions/3fd3b67012d7_fix_matches_unique_constraint_add_.py:23-28`, `listener/matcher.py:117-133`.
   - Evidence: adding `product_id` permits two Match rows for the same user/channel/message when two products match; notifier iterates both rows.
   - Consequence: a user can receive duplicate notifications for one Telegram post, directly violating ISS-011.
   - Correction: restore user/channel/message idempotency or introduce a separate notification-delivery identity that deduplicates multiple product matches into one delivery.

2. **CRITICAL — Early `post_cache` commit can turn transient failure into permanent data loss.**
   - Evidence: detailed in `tasks/active/ISS-008/REVIEW.md`.
   - Correction: make claim/process/finalization recoverable and explicitly model failed/in-progress state.

### ISS-012 — Match history

Verdict: **CHANGES REQUESTED**

1. **MAJOR — The current backend suite fails newest-first ordering.**
   - Location: `backend/app/api/matches.py:39-40`, `backend/tests/test_matches.py::TestListMatches::test_ordered_newest_first`.
   - Evidence: the test expected message 41 first but received 40; ordering only by `created_at DESC` is nondeterministic when timestamps tie.
   - Consequence: pagination can reorder or repeat records across requests.
   - Correction: add a deterministic secondary order key and make the fixture timestamps express the intended chronology.

2. **MAJOR — The API does not provide the required photo URL.**
   - Location: `backend/app/schemas/match.py:18-20`, match response assembly.
   - Evidence: response exposes `photo_file_id`, not the photo URL named in the acceptance criteria.
   - Consequence: clients cannot render the promised image without depending on Telegram-internal identifiers.
   - Correction: define and return a usable photo resource/URL contract, or formally revise the criterion.

### ISS-013 — Unit tests

Verdict: **OUT OF SCOPE / PARTIALLY PRESENT**

Matcher unit tests exist and pass, but they currently encode the disputed no-include behavior. They therefore provide regression evidence for the implementation, not proof of the documented acceptance contract.

### ISS-014 — User administration

Verdict: **OUT OF SCOPE**

No merge blocker is assigned solely for this deferred feature. The task list should remain explicit that only channel administration is implemented.

### ISS-015 — Frontend pages

Verdict: **BLOCKED**

1. **MAJOR — Automatic access-token refresh is missing.**
   - Location: `frontend/src/api/client.ts`.
   - Evidence: a 401 is thrown directly; the client does not call `/auth/refresh` and retry the original request.
   - Consequence: users are forced out after the short-lived access cookie expires despite having a valid refresh token.
   - Correction: implement a single-flight refresh/retry flow with loop protection and tests.

2. **MAJOR — The required dashboard route is absent.**
   - Location: `frontend/src/App.tsx:21`.
   - Evidence: the index redirects to `/products`; no `/dashboard` route is implemented.
   - Correction: implement the accepted dashboard or revise the task scope.

3. **MAJOR — There are no executable frontend tests.**
   - Location: `frontend/package.json:12`.
   - Evidence: `npm run test` is a successful echo command.
   - Consequence: auth refresh, routing, forms, API contracts, and error states have no automated regression coverage.
   - Correction: add a real test runner and cover the critical user journeys.

4. **MAJOR — Frontend lint cannot run.**
   - Evidence: ESLint 9 reports that no flat config exists.
   - Correction: add the config and include lint in a passing release gate.

5. **MINOR — Match-history errors are silently presented as empty data.**
   - Location: `frontend/src/pages/MatchesPage.tsx:26`.
   - Evidence: the request catch block is empty.
   - Consequence: operational/API failures look like “no matches,” misleading users and support.
   - Correction: preserve an error state and offer retry feedback.

### ISS-016 — Production hardening

Verdict: **DEFERRED / OUT OF SCOPE**

The static health endpoint and basic logging do not prove the deferred production criteria (listener health, full structured logging, TLS, backup/restore, and operational recovery). Do not describe the current system as production-hardened until this task is activated and verified.

## Priority correction order

1. Fix ISS-008/011 transaction and idempotency design so failures are retryable and one post does not create duplicate delivery.
2. Implement ISS-010’s required notification behavior and retry/error classification.
3. Resolve ISS-009 rule semantics and reject empty normalized rules in ISS-006.
4. Repair the release gate: frontend ESLint, real frontend tests, and listener checks in `just check`.
5. Fix ISS-007 API contract/atomic linking and ISS-012 deterministic history ordering.
6. Add fail-closed secret validation and atomic invitation use, then implement the promised fixed-user seed path.
7. Reconcile `docs/TASKS.md` and all task workspaces with the verified repository state.

## Review boundary

- No production code was changed by this review.
- Docker-backed checks ran successfully initially; a later attempt to inspect Alembic heads through Compose was blocked by Docker socket permission. The migration files were inspected statically and the earlier `alembic check` result is recorded separately.
- Because the repository is an unborn Git worktree with all files untracked, commit-based provenance and a clean diff baseline could not be established.
