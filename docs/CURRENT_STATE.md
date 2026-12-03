# Current State

Last updated: 2026-08-05

## Working features

- Docker Compose development topology: PostgreSQL, FastAPI, listener, React frontend, Nginx.
- Cookie-based authentication with access/refresh tokens and admin/member roles.
- Admin Telegram-channel management.
- Member product and normalized include/required/exclude rule management.
- Telegram account linking through a one-time bot token.
- Telethon listener with channel refresh, transactional message matching, duplicate recovery, grouped notification delivery, photo send, retry/backoff, and Forbidden cleanup.
- Deterministically ordered member match history.
- Dashboard, products, matches, account linking, and admin-channel frontend pages.
- Idempotent fixed admin/member provisioning through `just seed`.

## Active task

- ISS-017 — full review remediation passed automated verification and independent review; real Telegram human verification remains.

## Verification gates

- `just lint`: backend + listener + frontend.
- `just typecheck`: backend + listener + frontend.
- `just test`: backend + listener + real frontend Vitest suite.
- `just check`: all gates above.

## Known limitations

- Telegram send success and DB acknowledgement cannot be globally atomic; a crash in that narrow boundary may produce at-least-once delivery.
- Telethon file-session provisioning requires a one-time interactive OTP login and persists at `SESSION_PATH`.
- ISS-016 production hardening (TLS, backup/restore, full health/observability) remains deferred.
- Real Telegram end-to-end delivery still requires human verification with valid credentials.

## Next exact action

Complete the real Telegram human verification checklist, then leave merge approval to the human developer.
