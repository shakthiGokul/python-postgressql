# TODO

## In progress / up next

- [x] First migration: `create customers table`
- [x] Remove `Base.metadata.create_all` from the lifespan in `src/server/main.py`
- [x] Versioned routing: all endpoints under `/api/v1`, auth router mounted
- [x] Settings per environment (`dev` / `production`) with pydantic-settings + `.env.example`
- [x] Password hashing (pwdlib + Argon2) and JWT access token on login (PyJWT)
- [ ] Create `.env.dev` from `.env.example` (production values go on the hosting platform)
- [x] Import the auth model in `migrations/env.py`, then migration: `add account status and auth table` (applied to dev)
- [ ] Apply the same migration to production: `APP_ENV=production uv run alembic upgrade head`
- [ ] Customer endpoints: get one, replace (PUT), delete
- [x] Signup creates customer + auth together in one transaction (client never sends `customer_id`)
- [x] Login: same 401 + same message for unknown user and wrong password; dummy-hash timing check
- [x] Account-first flow: signup creates only the auth row (auth generates `customer_id`, holds `account_status`); customers is the profile linked to it
- [ ] Customer (profile) flow: `get_current_user` dependency, then "create/update my profile" + "get my profile" using the ID from the token; protect or remove the open customer list
- [x] Fix iCloud hidden-file issue: venv moved to `~/.venvs/python-postgressql`, `.venv` is a symlink to it (`.nosync` alone didn't stop iCloud)

## Production grade

### 0. Sessions in Redis
- [ ] Redis locally (Docker) and managed Redis in production (Upstash / Redis Cloud / platform add-on); `REDIS_URL` in settings
- [ ] On login, store a session keyed by the token ID (`jti`) → customer ID, with a TTL equal to the token lifetime
- [ ] `get_current_user` dependency: verify JWT → check the session exists in Redis → load the customer
- [ ] Logout = delete the session key (a JWT alone can't be revoked; Redis makes logout and "log out all devices" possible)
- [ ] Refresh tokens: long-lived, stored and rotated in Redis; each refresh issues a new pair and invalidates the old one
- [ ] Cache hot reads (e.g. customer by ID) with short TTLs; clear on update/delete

### 1. Deployment
- [ ] Decide the model: whole app as one service (Render / Railway / Fly.io / Cloud Run) vs one function per endpoint (AWS Lambda + API Gateway via Mangum). Start with one service — simpler, one deploy, no cold starts; split out an endpoint later only if it needs to scale on its own
- [ ] Dockerfile: multi-stage, non-root user, includes `migrations/` and `alembic.ini`
- [ ] Production server: multiple uvicorn workers (or gunicorn + uvicorn workers), no reload
- [ ] Neon branches: `dev` and `main` (production), one `DATABASE_URL` each; `APP_ENV=production` set on the platform
- [ ] Pre-deploy step runs `alembic upgrade head`
- [ ] Git flow: PR → CI → merge to `main` → auto-deploy; rollback plan (redeploy the previous image)
- [ ] Liveness `/health` + a readiness check that also pings the DB and Redis
- [ ] Graceful shutdown: dispose the DB engine (done) and close Redis

### 2. Code quality
- [ ] Ruff (lint + format) and mypy configured in `pyproject.toml`
- [ ] pre-commit hooks running ruff + mypy before every commit
- [ ] Tests with pytest + FastAPI TestClient (needs `httpx2`), against a separate test database / Neon branch
- [ ] Coverage report; start with the auth and customer routes
- [ ] Move shared pieces into one place: `commit_or_rollback`, password hasher, token creation → `core/security.py`
- [ ] CI on pull requests (GitHub Actions): lint, type-check, tests, and on a temporary Neon branch run `alembic upgrade head` + `alembic check` (optional: `downgrade -1` then `upgrade head`)

### 3. API request validation
- [ ] Strict Pydantic schemas: lengths, formats (email, phone pattern), `extra="forbid"` so unknown fields are rejected
- [ ] Normalise input (trim spaces, lowercase usernames/emails) before saving and before checking
- [ ] Cap pagination (e.g. `limit` max 100) so one request can't pull the whole table
- [ ] One consistent error body for every error (code, message, details) instead of FastAPI's mixed defaults
- [ ] Request body size limit

### 4. Logging and error handling
- [ ] Structured JSON logs (structlog, or stdlib logging with a JSON formatter); log level from settings
- [ ] Request ID middleware: every request gets an ID, included in every log line and in the response header
- [ ] Global exception handler: unexpected errors → log full details server-side, return a generic `500 Internal Server Error` (never stack traces or SQL to the client)
- [ ] Map known failures: DB unreachable → `503 Service Unavailable`; integrity errors → `409`
- [ ] Never log passwords, tokens, or full database URLs
- [ ] Access logs: method, path, status, duration

### 5. Error monitoring and alerting
- [ ] Sentry (or similar) for exceptions, tagged with environment (`dev` / `production`) and release version
- [ ] Uptime monitor hitting `/health` (Better Stack / UptimeRobot) → alert when the server is down (the app can't report its own outage)
- [ ] Metrics: request rate, error rate, latency; alerts on spikes
- [ ] Neon alerts for connection limits and slow queries

### 6. Security
- [ ] Rate limiting on login/signup (slowapi or Redis-based) + temporary lockout after repeated failures
- [ ] Protect customer routes with `get_current_user`; a customer can only read/change their own data
- [ ] CORS: allow only known frontend origins
- [ ] HTTPS only + security headers (HSTS, `X-Content-Type-Options`, …)
- [ ] Secrets only in env vars / platform secret store; different per environment; rotation plan
- [ ] Dependency vulnerability scanning (`pip-audit`, Dependabot / GitHub security alerts)
- [ ] Public IDs: add a UUID column instead of exposing the sequential `customer_id` in URLs
- [ ] Password rules: block common/breached passwords; upgrade old hashes with `verify_and_update`

### 7. Missed from the original list
- [ ] Database backups + restore drill (Neon point-in-time restore, tested at least once)
- [ ] Migration safety: "expand, then contract" (e.g. add `address` optional → backfill → make required later); never edit an applied migration; no manual production schema changes; `alembic merge` for multiple heads; concurrent indexes, `lock_timeout`, and a Neon branch snapshot before risky migrations on large tables
- [ ] Timeouts everywhere: DB statement timeout, Redis timeout, request timeout
- [ ] Sync vs async: sync routes are fine for now; move to async SQLAlchemy + async Redis when load demands it
- [ ] API docs for clients (OpenAPI exported per version) + a changelog for breaking changes
- [ ] Data privacy: what personal data is stored, who can see it, how a customer's data is deleted
- [ ] Client ID / secret (client credentials) if other services need to call the API
- [ ] Load test (Locust / k6) before going live
