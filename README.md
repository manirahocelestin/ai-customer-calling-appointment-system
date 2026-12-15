# CallPilot AI

CallPilot AI is a responsive front-end prototype for managing fictional customers, appointments, reminder simulations, calling simulations, and operational reports. It is designed for the MSIT 5910 Capstone Phase 1 scope.

## Run the application

Requirements: Node.js LTS.

```powershell
npm.cmd install
npm.cmd run dev
```

Open the local URL printed by Vite. Run a production build with `npm.cmd run build`.

The workspace now requires the FastAPI authentication service and PostgreSQL. If they are not running, the frontend shows an unavailable sign-in screen; see the local API and first administrator instructions below.

## Technology

React, TypeScript, and Vite. In mock mode, application data is shared in React state only; refreshing the browser resets the demo. Optional API mode uses a shared frontend data service to load and save through FastAPI.

## Implemented workflows

- Dashboard metrics, upcoming appointments, and recent activity derived from shared demo state.
- Customer directory search, status and consent filters, detail panel, and prefilled appointment creation.
- Appointment list and calendar views, month/week/day navigation, creation, editing, validation, and cancellation confirmation.
- Reminder filters, detail view, consent blocks, and local success/failure simulations.
- Consent-gated call simulation with staged progression and synthetic outcomes.
- Searchable call history and details without audio or transcripts.
- Temporary assistant configuration with a live text greeting preview.
- Date-filtered operational reports and validated business settings.

All names, phone numbers, and email addresses are fictional. Neither mode contacts customers, uses a microphone, places calls, or sends reminders. Calling and reminder actions remain simulations.

## Local API mode and authentication

Authentication always uses FastAPI and PostgreSQL. Business data can remain in mock mode (the default) or use the existing API data service. To configure the local backend and first administrator, install backend dependencies and configure the ignored backend environment file:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item backend/.env.example backend/.env
# Edit backend/.env with the local PostgreSQL password and frontend origin.
.\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal, select API mode for that Vite process:

```powershell
npm.cmd run dev -- --host 127.0.0.1
```

Set `$env:VITE_DATA_MODE = 'api'` and `$env:VITE_API_BASE_URL = 'http://127.0.0.1:8000'` in the second terminal before `npm.cmd run dev -- --host 127.0.0.1` to use PostgreSQL for business data. Otherwise, leave data mode as `mock`; sign-in is still required. The API only binds to localhost and CORS permits the single `FRONTEND_ORIGIN` in `backend/.env`. Keep the browser URL host aligned with that origin. Database credentials stay in `backend/.env`; do not copy them into Vite variables or commit that file. Alembic migrations add the optional schema without dropping the existing customer or appointment records. Seed records are inserted only into empty tables.

The local API exposes customers, appointments, reminders, simulated call history, assistant settings, and business settings. Dashboard and report values are computed from the API data in the existing React UI. Install/update the schema with Alembic before starting FastAPI.

## Secure sign-in and first administrator

The application now requires the local FastAPI authentication service, including when business data is in mock mode. The browser receives an HTTP-only session cookie; authentication does not use a frontend password or a demo credential. Keep the backend bound to localhost during local development.

`backend/.env` now contains a generated, one-time setup token. Copy that value into the first-run setup form, keep it private, and remove the `ADMIN_SETUP_TOKEN` line after creating the first administrator. For a fresh environment where no token is present, generate one in PowerShell and add it to the ignored file:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(32))"
```

Apply the additive migration and start the backend, then visit the Vite URL. The first-run page asks for that token and lets you create the company and administrator password. The token is required only for the first account and should be removed from `backend/.env` after setup. Existing tables and records are preserved.

Passwords use Python's scrypt password hash. Sessions store only a hash of a random token and expire after 12 hours, or 8 days when Remember me is selected. Five failed attempts for an identifier or source IP trigger a 15-minute lockout. Set `COOKIE_SECURE=true` when HTTPS is enabled (including when TLS terminates at a reverse proxy).

Password recovery, MFA, email verification, user invitation, granular roles, audit logs, and company-scoped operational records are not implemented in this phase. The forgot-password label is informational until email delivery is configured. The first administrator is the only account-creation path so far. Although business APIs now reject unauthenticated requests, operational records remain in the legacy shared demo schema and are not yet isolated by company; do not add multiple companies/users until that later phase is implemented.
