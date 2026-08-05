# Test Evidence

| Area | Command | Result |
|---|---|---|
| Backend auth/config/seed | focused backend test group | 31 passed |
| Backend remaining | remaining backend test files | 72 passed |
| Listener | `pytest tests/ -q` | 63 passed |
| Frontend | lint + typecheck + Vitest + build | 4 tests and all gates passed |
| Backend/listener quality | ruff + mypy | passed |
| Migration | `alembic check` | no new operations |
| Compose | `docker compose config --quiet` | passed |

## TDD red evidence

- Listener behavior tests: 9 expected failures before implementation.
- Startup cleanup: missing `_start_clients` before implementation.
- Backend focused behavior: 10 expected failures before implementation.
- Seed: missing `app.seed` before implementation.
- Frontend: 3 expected behavior failures plus missing dashboard before implementation.

## Boundaries

- All 103 backend tests passed in two groups due the environment command-duration boundary.
- `python-jose` deprecation warnings remain.
- `npm audit --omit=dev --audit-level=high` passed; two moderate React Router advisories remain and the offered fix requires a breaking v7 upgrade.
- Real Telegram delivery requires human credentials and was not executed.

## Independent review evidence

- Final reviewer verdict: **READY**.
- No BLOCKER, CRITICAL, or MAJOR finding remains.
- The same-event-loop notifier concurrency regression test passed with two real
  PostgreSQL sessions.

## Human verification

- [ ] Link a real Telegram account and receive a text notification.
- [ ] Receive one photo notification for a post matching two products.
- [ ] Confirm the file session persists across listener restart.
