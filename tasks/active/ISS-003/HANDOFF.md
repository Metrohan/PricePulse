# ISS-003 Handoff

## Status: COMPLETED

22/22 auth tests pass. Docker image rebuilt and verified.

## What was implemented

| File | Purpose |
|------|---------|
| `backend/app/schemas/auth.py` | RegisterRequest, LoginRequest, UserResponse Pydantic models |
| `backend/app/core/security.py` | bcrypt hash/verify, JWT create/decode, refresh token generation, `jti` nonce |
| `backend/app/core/rate_limit.py` | SlidingWindowRateLimiter (thread-safe, in-process), `reset()` for test isolation |
| `backend/app/core/dependencies.py` | `get_current_user`, `require_admin` FastAPI dependencies |
| `backend/app/api/auth.py` | 5 endpoints: register, login, refresh, logout, me |
| `backend/app/main.py` | Auth router included |
| `backend/tests/conftest.py` | Per-test DB rollback via savepoint, rate limiter reset fixture |
| `backend/tests/test_auth.py` | 22 tests across 5 endpoint groups |
| `backend/requirements.txt` | Replaced `passlib[bcrypt]` with `bcrypt==4.2.0` |

## Key decisions

- **bcrypt directly** (no passlib): passlib is unmaintained; bcrypt 4.x broke its internal detection logic.
- **jti in JWT**: random 8-byte nonce makes every access token unique, enabling future revocation.
- **Rate limiter reset in tests**: `autouse` fixture clears the singleton window between tests.
- **`db.commit()` in savepoint session**: with `join_transaction_mode="create_savepoint"`, commits release/create savepoints within the outer transaction; data is visible to subsequent calls in the same test.

## Remaining risks

- `python-jose` uses `datetime.utcnow()` (deprecated in Python 3.12). Upstream issue; no fix needed now.
- Rate limiter is in-process only — does not survive restarts or scale across multiple API instances.
- No email verification step in registration (by design for MVP).

## Next task

**ISS-004** — Invitation management admin endpoints (`POST /admin/invitations`, `GET /admin/invitations`, `DELETE /admin/invitations/{id}`).
