# CallPilot implementation checklist

## Assessment

- React 19, TypeScript, and Vite frontend; the existing screens use one shared React state store and optional API data service.
- FastAPI and SQLAlchemy backend already existed with customer, appointment, reminder, call history, assistant settings, and business settings endpoints.
- PostgreSQL database `callpilot_ai_db` was reachable. Before the authentication change it had migration `0001_callpilot` and populated legacy business tables. No account or company tables existed.
- Existing operational API routes had no authentication. The previous frontend was a fictional demo and did not call customers.
- The existing schema and demo records were kept. Migration `0002_authentication` adds account, company, session, and login-attempt tables only.
- Corrupted interface punctuation and symbols in frontend source were corrected and source files remain UTF-8.

## Phase 2 complete in this change

- One-time administrator setup protected by a separately generated `ADMIN_SETUP_TOKEN`.
- A random first-run setup token has been placed in the ignored local `backend/.env`; it is never emitted by the app or included in source control. Remove it after creating the administrator.
- Company administrator account with username, email, and scrypt password hash.
- Login by username or email, generic authentication errors, identifier/IP-based 15-minute lockout after five failures, and last-login timestamp.
- Database-backed sessions with random browser token, only its SHA-256 hash in PostgreSQL, HTTP-only/SameSite=Lax cookie, and 12-hour or 8-day expiration.
- Logout revokes the database session. All existing business API routes reject unauthenticated calls.
- Responsive login and first-run setup pages; informational password recovery text until email delivery is configured.
- `COOKIE_SECURE=true` option for HTTPS deployments.

## Pending

- User invites and account management, granular roles/permissions, password reset, MFA, email verification, password change, active-session management, audit logs, and login history.
- Company/branch ownership on operational records and tenant-scoped queries. Existing legacy customer and appointment data remains shared demo data; multi-company use is not ready.
- Email and telephony integrations, company settings center, persistent automation, database backups, billing, and commercial deployment hardening.
- Production deployment must use HTTPS, set `COOKIE_SECURE=true`, keep the one-time setup token private, and configure origin allowlists and secret management.

## Verification performed

- Frontend TypeScript project build passed, and Vite production build passed using its runner config loader.
- Python compile checks passed for backend and Alembic sources.
- PostgreSQL migration advanced to `0002_authentication` without dropping existing tables or records.
- Live API smoke check returned `200` for health and setup status, and `401` for an unauthenticated appointments request.
- The Python environment lacks the optional Starlette `TestClient` dependency (`httpx2`), so the API smoke check used a local Uvicorn server and HTTP requests instead.
