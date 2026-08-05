# ISS-003 Test Results

## Command

```
docker compose run --rm api python -m pytest tests/test_auth.py -v
```

## Result

**22/22 passed** — 2026-08-04

```
tests/test_auth.py::TestRegister::test_success PASSED
tests/test_auth.py::TestRegister::test_invite_marked_used PASSED
tests/test_auth.py::TestRegister::test_expired_token PASSED
tests/test_auth.py::TestRegister::test_invalid_token_format PASSED
tests/test_auth.py::TestRegister::test_used_token_rejected PASSED
tests/test_auth.py::TestRegister::test_duplicate_email PASSED
tests/test_auth.py::TestRegister::test_duplicate_username PASSED
tests/test_auth.py::TestRegister::test_short_password_rejected PASSED
tests/test_auth.py::TestLogin::test_login_with_username PASSED
tests/test_auth.py::TestLogin::test_login_with_email PASSED
tests/test_auth.py::TestLogin::test_wrong_password PASSED
tests/test_auth.py::TestLogin::test_unknown_user PASSED
tests/test_auth.py::TestLogin::test_inactive_user_rejected PASSED
tests/test_auth.py::TestLogin::test_rate_limit PASSED
tests/test_auth.py::TestMe::test_unauthorized PASSED
tests/test_auth.py::TestMe::test_authorized PASSED
tests/test_auth.py::TestMe::test_inactive_user_rejected PASSED
tests/test_auth.py::TestRefresh::test_refresh_issues_new_access_token PASSED
tests/test_auth.py::TestRefresh::test_no_refresh_token PASSED
tests/test_auth.py::TestRefresh::test_revoked_refresh_token PASSED
tests/test_auth.py::TestLogout::test_logout_clears_cookies PASSED
tests/test_auth.py::TestLogout::test_logout_revokes_refresh_token PASSED
```

## Bugs found and fixed during test run

1. **passlib + bcrypt 4.x incompatibility** — `passlib` reads `bcrypt.__about__.__version__` which doesn't exist in bcrypt ≥ 4.0.0; its internal wrap-bug detection then hashes a 200-byte string which bcrypt 4.x now rejects. Fix: replaced `passlib[bcrypt]` with direct `bcrypt==4.2.0` calls in `security.py`.

2. **Rate limiter cross-test contamination** — `login_limiter` is a module-level singleton; `test_rate_limit` exhausted the window for the test client IP, blocking subsequent login attempts in later tests. Fix: added `SlidingWindowRateLimiter.reset()` and an `autouse` fixture in `conftest.py` that clears it before each test.

3. **JWT uniqueness** — `test_refresh_issues_new_access_token` compared raw token strings; if login and refresh complete within the same second, the JWT payload is identical and so are the tokens. Fix: added `jti: secrets.token_hex(8)` to access token payload (standard practice, enables future revocation).

## Warnings (non-blocking)

- `python-jose` uses `datetime.utcnow()` internally — deprecation warning from Python 3.12; not actionable from our side (upstream issue).
- `pytest-asyncio` `asyncio_default_fixture_loop_scope` unset — cosmetic; no impact on results.

## Coverage

| Area | Tests |
|------|-------|
| Registration | invite validation, expiry, reuse, duplicate email/username, weak password |
| Login | by email, by username, wrong password, unknown user, inactive, rate limit |
| Auth guard | unauthenticated, authenticated, inactive-after-login |
| Refresh | new token issued, missing cookie, revoked token |
| Logout | cookie cleared, DB token revoked |
