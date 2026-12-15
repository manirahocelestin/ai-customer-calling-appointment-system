# CallPilot AI Unit Test Report

## Scope and approach

This report covers behavior that exists in the current implementation. The frontend supports customer directory search and filters, appointment form validation and conflict detection, consent gated call simulations, dashboard metrics, date range reports, and API data requests. The FastAPI backend supports appointment slot validation, authentication sessions and password hashing, and request schema validation.

Customer create/edit endpoints and role specific permission rules are not implemented. The backend stores a role on each user and currently creates the first user as a Company Administrator, but authenticated routes use the same `require_user` check for every active user. Customer management tests therefore cover directory search/filter behavior; role tests verify that the existing role is returned without exposing the password hash. No unimplemented behavior is represented as passing functionality.

The database dependency in the backend tests is replaced by a small fake session. `tests/conftest.py` sets a disposable local test URL before importing the backend; tests do not open a database connection. Frontend API tests inject a stubbed `fetch` implementation and do not send requests to a real API.

## Frontend test cases

| Test ID | Tested module / behavior | Expected result | Actual result | Status |
|---|---|---|---|---|
| FE-CUS-01 | `filterCustomers`: name, phone, email search and case handling | Matches each searchable field without case sensitivity | All matched expected customer rows | PASS |
| FE-CUS-02 | `filterCustomers`: status and consent filters | Applies both filters together; blank search keeps eligible rows | Returned only the active, consent-granted customer | PASS |
| FE-CUS-03 | `filterCustomers`: unmatched query | Returns an empty list | Returned an empty list | PASS |
| FE-APT-01 | `findAppointmentConflict`: overlap and nested interval | Rejects overlapping slots | Detected both overlap cases | PASS |
| FE-APT-02 | `findAppointmentConflict`: adjacent boundary, cancelled row, date and edit exclusion | Allows exact end-to-start adjacency and excludes irrelevant rows | Allowed each expected slot | PASS |
| FE-APT-03 | `validateAppointmentDraft`: required fields, time format, past boundary and duration | Rejects invalid drafts; accepts minimum positive duration and valid future time | All boundary and negative assertions matched | PASS |
| FE-CALL-01 | `canSimulateCall`: consent, active status, appointment ownership/status | Allows only active, consent-granted customer with a matching non-cancelled appointment | Allowed only the eligible case | PASS |
| FE-CALL-02 | `applyCallOutcome`: call status management | Confirms the linked appointment only for “Appointment confirmed” | Updated only the expected appointment | PASS |
| FE-DASH-01 | `dashboardStatistics`: counts, exclusions and ordering | Excludes cancelled appointments and sorts upcoming appointments | Metrics and ordering matched expected values | PASS |
| FE-DASH-02 | `dashboardStatistics`: empty data | Returns zero metrics and no upcoming rows | Returned zero metrics and an empty list | PASS |
| FE-REPORT-01 | `reportStatistics`: inclusive date range and status grouping | Includes range endpoints and counts completed reminder simulations only | Counts and breakdowns matched | PASS |
| FE-REPORT-02 | `reportStatistics`: no activity in range | Returns zero totals | Returned zero totals | PASS |
| FE-API-01 | `createApiDataService.load`: external request isolation | Loads all six collections and retains fallback fields | Six stubbed calls returned expected state | PASS |
| FE-API-02 | API appointment update: HTTP method, JSON body and encoded ID | Sends a PATCH with encoded appointment ID | Stub received expected request | PASS |
| FE-API-03 | API unauthorized response | Dispatches unauthorized event and surfaces API detail | Event and message matched expected behavior | PASS |
| FE-API-04 | API network and generic HTTP failures | Returns stable user-facing errors | Both failure paths matched expected messages | PASS |

## Backend test cases

| Test ID | Tested module / behavior | Expected result | Actual result | Status |
|---|---|---|---|---|
| BE-APT-01 | `validate_appointment_slot`: adjacency and unchanged edit | Allows non-overlapping adjacent slots and an unchanged slot | Both accepted | PASS |
| BE-APT-02 | `validate_appointment_slot`: overlap and past date | Returns HTTP 409 for overlap and HTTP 422 for past date | Both status codes matched | PASS |
| BE-SCHEMA-01 | `AppointmentIn`: duration boundaries | Accepts 1 and 1440 minutes; rejects 0 and 1441 | All four parameter cases matched | PASS |
| BE-AUTH-01 | Password hashing and verification | Verifies correct password and rejects wrong password or malformed hash | All assertions matched | PASS |
| BE-AUTH-02 | Identifier normalization | Hash is stable across case and surrounding whitespace | Hashes matched | PASS |
| BE-AUTH-03 | `require_user`: missing session | Rejects unauthenticated request with HTTP 401 | HTTP 401 returned | PASS |
| BE-AUTH-04 | `require_user`: expired session | Rejects expired session and deletes it | HTTP 401; fake DB recorded deletion and commit | PASS |
| BE-AUTH-05 | `require_user`: active valid session | Returns the authenticated active user | Returned the expected user object | PASS |
| BE-AUTH-06 | `require_user`: inactive account | Rejects account and deletes session | HTTP 401; fake DB recorded deletion | PASS |
| BE-AUTH-07 | `_user_response`: role and secret handling | Preserves current role field and omits password hash | Role present; hash absent | PASS |
| BE-SETUP-01 | `AdminSetupIn`: trimming and password boundary | Trims required identity fields and rejects a short password | Both schema cases matched | PASS |
| BE-BIZ-01 | `BusinessIn`: email and duration validation | Accepts valid values; rejects invalid email and zero duration | All schema assertions matched | PASS |

PyTest reports 15 passing cases because the duration boundary tests are parameterized.

## Commands and measured results

Commands run from the project root:

```powershell
npm.cmd test
npm.cmd run test:coverage
.\.venv\Scripts\python.exe -m pytest -q tests/test_backend_unit.py
npm.cmd run build
```

Final results:

```text
Vitest:       Test Files  2 passed (2); Tests  17 passed (17)
PyTest:       15 passed, 2 warnings
Production:   ✓ built in 9.21s
```

V8 coverage is configured for `src/domain/business.ts`, the extracted frontend business rules used by `src/App.tsx`:

| Metric | Measured | Covered |
|---|---:|---:|
| Statements | 100% | 52 / 52 |
| Branches | 100% | 51 / 51 |
| Functions | 100% | 27 / 27 |
| Lines | 100% | 35 / 35 |

This is coverage for the critical pure business-logic module, not a claim of 100% coverage for the entire React application or FastAPI backend. `dataService.ts` is tested with mocked requests but excluded from the V8 coverage denominator. The backend unit suite does not currently collect Python coverage.

## Issues found and changes made

1. **Vitest reported no test files.** No `*.test.ts` or `*.test.tsx` files or test command existed. Added two Vitest test files, an explicit Vitest test include pattern, and `test` / `test:coverage` package scripts.
2. **Critical frontend logic was embedded in large React component expressions.** Extracted validation, overlap checking, consent eligibility, outcome status changes, dashboard statistics, customer filtering, and report calculations into `src/domain/business.ts`. `src/App.tsx` now calls those same tested functions, keeping the existing UI and behavior connected to the tests.
3. **The API data service used global `fetch`, making isolated requests awkward to test.** Added `createApiDataService(fetcher, base)` with production defaults and injectable test dependencies. Application behavior still uses the same API endpoints and credentials policy.
4. **The project’s Vite/esbuild config loader failed with an access error in this Windows workspace.** The development server had required Vite’s native config loader. Configured Vitest and the build script to use the native loader; both tests and production build then completed successfully.
5. **Initial test fixture errors used `.test` email domains.** Pydantic’s actual `EmailStr` validator rejects that reserved domain. Updated fictional fixtures to use `example.com`; no application code change was needed for this test-data issue.
6. **A TypeScript type mismatch appeared while wiring the tested call outcome helper.** Made the helper generic so it preserves the full appointment record type; `npm.cmd run build` passes after the correction.

No incorrect business outcome was confirmed by the tests. FastAPI emits two deprecation warnings because the existing startup hook uses `@app.on_event("startup")`; this did not fail tests or affect the production build and was not changed as part of this testing task.

## Screenshot checklist for the capstone submission

Capture these source files in the editor:

- `src/domain/business.ts` — extracted scheduling, consent, dashboard, reporting, and call outcome logic.
- `src/domain/business.test.ts` — frontend unit cases and boundary/negative tests.
- `src/services/dataService.ts` and `src/services/dataService.test.ts` — injected request dependency and mocked API tests.
- `src/App.tsx` — call sites connecting the UI to tested logic.
- `backend/app/auth.py`, `backend/app/main.py`, and `backend/app/schemas.py` — existing backend functions under test.
- `tests/test_backend_unit.py` and `tests/conftest.py` — backend cases and isolated test DB configuration.
- `package.json` and `vite.config.ts` — test scripts and coverage configuration.
- `UNIT_TEST_REPORT.md` — this test plan and results.

Capture terminal output showing:

- `npm.cmd test` with both test files and all 17 tests passing.
- `npm.cmd run test:coverage` with the four V8 metrics at 100%.
- `.\.venv\Scripts\python.exe -m pytest -q tests/test_backend_unit.py` with 15 passed.
- `npm.cmd run build` with the successful Vite production build.

## Current limits

- Role specific authorization is not implemented, so role/permission differentiation cannot be tested without adding product behavior outside this assignment’s existing implementation.
- Customer creation and editing are not implemented; customer tests cover the existing directory search/filter behavior and appointment customer selection validation.
- These are unit tests with isolated API/database dependencies. They do not replace end-to-end browser tests or PostgreSQL integration tests.
