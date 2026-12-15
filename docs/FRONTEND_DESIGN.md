# CallPilot AI — Front-End Requirements and Design

**Document status:** Phase 1 design for review  
**Project:** MSIT 5910 Capstone  
**Scope:** Browser-based user interface only. No API, database, authentication service, telephony, AI service, or real customer communication is implemented in this phase.

## 1. Purpose and scope

CallPilot AI is a business-facing interface for reviewing customer records, appointments, reminders, simulated call activity, and operational results. The academic prototype front end should make these workflows understandable using clearly labeled fictional/demo data. It must not imply that a real call has been placed when the interface is only demonstrating a workflow.

This design defines the screens, navigation, front-end behavior, accessibility expectations, UI data contracts, and a proposed project structure. Backend requirements in the master brief are recorded only where they affect the interface; they are outside this implementation scope.

### Front-end prototype

- Responsive desktop-first web UI for a single demo business.
- Dashboard, customers, appointments, reminders, AI assistant settings, calling center simulation, call history, reports, and business settings.
- Search, filters, sorting, forms, confirmation dialogs, and client-side validation using mock data.
- Simulated call states and outcomes, visibly marked **Simulation**.
- No actual sign-in, persisted data, real phone calls, recordings, AI responses, or delivery of reminders.

### Later product direction

- Multiple business accounts and role-specific navigation.
- Integration with secured APIs, real authentication, server-side authorization, and persistent records.
- Live telephony, AI, and reporting only after separate product, privacy, compliance, and backend design review.

## 2. Front-end requirements

### Functional requirements

| ID | Requirement | Prototype acceptance behavior |
|---|---|---|
| FE-01 | Provide primary navigation to all defined product areas. | Sidebar links identify the active page and work at desktop and mobile widths. |
| FE-02 | Show a useful operational overview. | Dashboard displays appointment and simulated reminder/call summary cards, upcoming appointments, and recent activity from demo data. |
| FE-03 | Find and inspect customers. | Customer list supports text search and status/consent display; a detail panel shows contact preferences and appointment history. |
| FE-04 | Create and edit appointments. | Form validates required fields, date/time, and customer selection; successful demo submission updates client-side mock state. |
| FE-05 | Review calendar and appointment statuses. | Calendar/list views show appointments with readable status labels and controls to filter date/status. |
| FE-06 | Review scheduled reminders. | Reminder list shows due time, channel, related appointment, consent state, and simulated status; no reminder is sent. |
| FE-07 | Configure a demo AI assistant. | Settings form previews a greeting and exposes language/escalation options as local UI state. |
| FE-08 | Demonstrate a calling workflow safely. | Start simulation requires a clear simulation label and consent-eligible demo record; advancing the flow records a mock outcome only in client state. |
| FE-09 | Search call history. | History supports date/outcome filters and shows summary, intent, and duration; it does not expose audio or transcript recording. |
| FE-10 | Review basic analytics. | Report cards/charts distinguish demo metrics and provide readable text summaries. |
| FE-11 | Edit business-facing preferences. | Settings forms provide input validation and explicit save feedback; data is temporary in the prototype. |
| FE-12 | Communicate UI state and errors. | Loading, empty, success, validation, and failure states are designed consistently, even when demonstrated locally. |

### Non-functional requirements

- **Responsive:** usable at 360 px mobile width through wide desktop; tables adapt to cards or horizontal scrolling without hiding critical status.
- **Accessible:** semantic landmarks, keyboard navigation, visible focus, labeled controls, adequate contrast, non-color status cues, and accessible dialog behavior. Target WCAG 2.2 AA as a design goal.
- **Usable:** consistent page titles, action placement, status vocabulary, date/time formatting, and inline help for consent and simulation states.
- **Safe by design:** fictional data only; no real-call affordances without clear simulation context; sensitive values masked where appropriate.
- **Maintainable:** reusable layout, forms, tables, badges, dialogs, and typed front-end models; page components do not own API or persistence concerns.
- **Browser support:** current evergreen desktop and mobile browsers; exact support matrix to be set when implementation begins.

## 3. Information architecture and navigation

```text
CallPilot AI
├── Dashboard
├── Customers
├── Appointments
├── Reminders
├── AI Assistant
├── Calling Center (Simulation)
├── Call History
├── Reports
└── Business Settings
```

The global shell contains a collapsible left navigation, top bar with page context and demo-business selector, and a responsive content area. The prototype may show a demo-user avatar, but it must not present this as verified authentication.

## 4. Screen designs and behavior

### 4.1 Shared shell

```text
┌──────────────────────┬─────────────────────────────────────────────┐
│ CallPilot AI         │ Page title             Demo business · User │
│ Dashboard            ├─────────────────────────────────────────────┤
│ Customers            │ Breadcrumb / contextual actions            │
│ Appointments         │                                             │
│ Reminders            │ Main page content                          │
│ AI Assistant         │                                             │
│ Calling Center       │                                             │
│ Call History         │                                             │
│ Reports              │                                             │
│ Settings             │                                             │
└──────────────────────┴─────────────────────────────────────────────┘
```

On small screens, navigation becomes a labeled menu drawer. Active navigation is conveyed by text and an indicator, not color alone.

### 4.2 Dashboard

**Layout:** page heading and date range; four summary cards; appointments due/upcoming table; reminder/call activity panel; recent activity list.  
**Actions:** change date range, open appointment/customer detail, navigate to filtered history.  
**Validation/behavior:** date range must have start ≤ end; unavailable metrics display “No demo data” instead of zero where zero would be misleading. Every simulated metric is labeled.

### 4.3 Customers

**Layout:** title and “Add customer” action; search and consent/status filters; table with name, phone (partially masked), next appointment, consent, and status; side panel/detail page with contact preferences and history.  
**Actions:** search, filter, add/edit customer, inspect history.  
**Validation:** name required; phone required and format checked; consent is an explicit state (`Granted`, `Not recorded`, `Opted out`) and is never assumed. Demo form explains that changes are temporary.

### 4.4 Appointments

**Layout:** month/week/list switcher, date navigation, status filters, calendar grid or appointment list, and create/edit appointment form.  
**Actions:** create, edit, cancel, confirm, open customer detail.  
**Validation:** customer, service/reason, date, and start time required; end must follow start; past appointment warning; overlap warning in demo data. The UI must not claim conflict prevention backed by a server.

### 4.5 Reminders

**Layout:** status summary; queue table with due date, customer, appointment, consent, attempt, and status; filters for due/status.  
**Actions:** inspect reminder, mark as simulated/reviewed, open associated appointment.  
**Validation/behavior:** ineligible consent states are visibly blocked from simulation. “Send” is not offered; demo interaction uses “Preview simulation”.

### 4.6 AI Assistant

**Layout:** assistant identity and disclosure preview; greeting editor; language selector; allowed intents; escalation behavior; preview conversation card.  
**Actions:** edit local settings, preview greeting, restore sample configuration.  
**Validation:** greeting required and length-limited; disclosure text remains visible in preview; settings are not represented as deployed to a live agent.

### 4.7 Calling Center (Simulation)

**Layout:** prominent Simulation banner; eligible demo customer/appointment selector; consent summary; simulated call timeline; outcome controls.  
**Actions:** start, pause, complete or cancel a simulated call; select one of confirmation, reschedule request, cancellation request, question, human assistance, or unclear.  
**Validation/behavior:** require a demo customer, appointment, and eligible consent state; show confirmation before start. State progresses through `Ready → Simulating → Outcome recorded` or `Cancelled/Failed`. All events are local mock state; no dialing, audio capture, or recording occurs.

### 4.8 Call History

**Layout:** date range, outcome and intent filters; searchable table; detail drawer with call metadata and short synthetic summary.  
**Actions:** search, filter, inspect details, open related customer/appointment.  
**Validation/behavior:** filter dates must be valid; no recordings or full transcripts are included in the prototype.

### 4.9 Reports

**Layout:** date-range control; KPI cards; confirmation/outcome visualization; calls by outcome; data table with accessible text equivalent.  
**Actions:** change range, inspect a metric, export mock CSV only if included in implementation scope.  
**Validation/behavior:** explicitly identify demo data and selected period; charts have labels and summaries and do not rely on color alone.

### 4.10 Business Settings

**Layout:** business profile, time zone and operating hours, reminder preferences, escalation contact, and communication preferences.  
**Actions:** edit and save local settings.  
**Validation:** required business name/time zone; valid time ranges; closing time follows opening time; explicit unsaved-changes feedback. No secrets or provider credentials are collected in the front end.

### 4.11 Login (future interface only)

The master scope names a login screen, but this front-end phase does not implement authentication. A later login design should include email/password, accessible errors, password visibility control, recovery link, and session-expiry behavior. Prototype access should be described as a local demo, not secure sign-in.

## 5. Visual system

- **Color:** deep navy/blue for primary navigation and actions; white surfaces; neutral gray page background and borders; semantic green/amber/red with text labels and icons.
- **Typography:** system sans-serif stack for performance and platform familiarity; clear hierarchy for page title, section title, body, helper text, and metadata.
- **Spacing:** consistent 4/8 px rhythm; restrained card borders/shadows; generous table and form spacing.
- **Components:** application shell, page header, KPI card, data table, filter bar, status badge, form field, empty state, alert, modal/drawer, chart wrapper, and simulation banner.
- **Interaction:** consistent primary/secondary/destructive actions; destructive changes require a confirmation dialog; successful saves use inline status plus accessible announcement.

## 6. Front-end architecture

```mermaid
flowchart LR
  U[Business user] --> B[Browser]
  B --> S[App shell and routing]
  S --> P[Page components]
  P --> C[Shared UI components]
  P --> D[Typed demo data and client state]
  D --> A[Front-end adapter interface]
  A -. future only .-> API[Backend API]
  API -. future only .-> SV[Services and data]
```

Pages should depend on typed view models and a small data adapter, not on database or telephony details. The prototype adapter returns local fictional records and stores only ephemeral browser state. A later API adapter can implement the same interface after backend contracts are approved.

### Suggested UI entities

`Customer`, `Appointment`, `Reminder`, `CallSummary`, `AssistantSettings`, and `BusinessPreferences`. Each record should have a stable demo identifier and explicit status/consent enums. UI models are not a database schema and must not be treated as authoritative persisted records.

### State and error patterns

Every data-oriented page should support `loading`, `success`, `empty`, and `error` view states. Forms track `idle`, `invalid`, `saving`, `saved`, and `save failed`. The demo implementation may simulate these states, but it must not claim successful server persistence.

## 7. Front-end module interaction diagram

```mermaid
flowchart TD
  Shell[Navigation shell] --> Dash[Dashboard]
  Shell --> Cust[Customers]
  Shell --> Appt[Appointments]
  Shell --> Rem[Reminders]
  Shell --> Assist[AI Assistant]
  Shell --> Sim[Calling Center simulation]
  Shell --> Hist[Call History]
  Shell --> Rep[Reports]
  Shell --> Settings[Business Settings]
  Cust -->|select customer| Appt
  Appt -->|appointment context| Rem
  Rem -->|eligible demo item| Sim
  Assist -->|preview configuration| Sim
  Sim -->|synthetic outcome| Hist
  Hist --> Rep
  Appt --> Dash
  Hist --> Dash
  Settings --> Assist
```

Arrows represent navigation/context sharing in the UI. They do not imply backend calls or automated execution.

## 8. Front-end data relationship diagram

This is a UI-oriented view of the domain only. It is not the required production ERD or a database design.

```mermaid
erDiagram
  CUSTOMER ||--o{ APPOINTMENT : has
  APPOINTMENT ||--o{ REMINDER : may_show
  APPOINTMENT ||--o{ CALL_SUMMARY : related_to
  CUSTOMER ||--o{ CALL_SUMMARY : appears_in
  BUSINESS_PREFERENCES ||--|| ASSISTANT_SETTINGS : configures
  CUSTOMER {
    string id
    string displayName
    string maskedPhone
    enum consentStatus
    enum status
  }
  APPOINTMENT {
    string id
    string customerId
    datetime startsAt
    enum status
  }
  REMINDER {
    string id
    string appointmentId
    datetime dueAt
    enum status
  }
  CALL_SUMMARY {
    string id
    string customerId
    string appointmentId
    enum outcome
    enum intent
  }
  BUSINESS_PREFERENCES {
    string businessName
    string timeZone
  }
  ASSISTANT_SETTINGS {
    string greeting
    string language
    string escalationMode
  }
```

## 9. Appointment reminder interaction flow

```mermaid
flowchart TD
  A[Open appointment] --> B{Customer consent eligible?}
  B -- No / unknown / opted out --> C[Show blocked state and reason]
  B -- Yes --> D[Preview simulated reminder]
  D --> E{User starts simulation?}
  E -- No --> F[Return to reminder list]
  E -- Yes --> G[Show AI disclosure and simulation banner]
  G --> H[Choose synthetic response]
  H --> I{Response intent}
  I -- Confirm --> J[Show simulated confirmation]
  I -- Reschedule/cancel --> K[Show staff follow-up required]
  I -- Help/unclear/question --> L[Show escalation or clarification outcome]
  J --> M[Add mock outcome to call history]
  K --> M
  L --> M
```

## 10. Proposed project structure

The repository is currently a blank workspace. When implementation is approved, use a front-end-only React/TypeScript client structure:

```text
callpilot-ai/
├── docs/
│   └── FRONTEND_DESIGN.md
├── public/
├── src/
│   ├── app/                 # app shell, routes, global providers
│   ├── assets/              # local visual assets
│   ├── components/          # shared UI components
│   ├── features/
│   │   ├── dashboard/
│   │   ├── customers/
│   │   ├── appointments/
│   │   ├── reminders/
│   │   ├── assistant/
│   │   ├── calling-simulation/
│   │   ├── call-history/
│   │   ├── reports/
│   │   └── settings/
│   ├── data/                # fictional seed data and demo adapter
│   ├── hooks/
│   ├── models/              # shared front-end types/enums
│   ├── styles/
│   └── main.tsx
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

No backend folders, migrations, provider SDKs, or secret configuration belong in this front-end-only implementation. React + TypeScript + Vite is proposed for a reusable SaaS-style UI; this differs from the master prompt's Streamlit prototype option and should be confirmed during review. Streamlit remains an option if the capstone specifically requires Python-first delivery.

## 11. Implementation roadmap (front end only)

1. **Review this design:** agree on React/TypeScript versus Streamlit, page scope, visual direction, and demo-only boundaries.
2. **Set up the UI shell:** scaffold the selected front-end tool, establish typography/color tokens, responsive navigation, and route placeholders.
3. **Build shared components:** buttons, fields, cards, tables, badges, alerts, modal/drawer, empty states, and accessible responsive behavior.
4. **Build read-only overview pages:** dashboard, customer list/detail, appointments/calendar, reminder queue, and call history using fictional data.
5. **Build local interactions:** forms, filters, appointment edits, assistant preview, and calling simulation with explicit non-persistent state.
6. **Build reports and preferences:** demo metrics, chart text alternatives, business settings, and save feedback limited to client state.
7. **Front-end review:** keyboard and mobile walkthrough, content/empty/error-state review, accessibility pass, and visual consistency review before any backend integration.

Each step should be reviewed before moving to the next major step, consistent with the project's development instructions. No implementation has started in this design phase.

## 12. Review decisions

- Confirm whether the academic deliverable should use **React + TypeScript** or **Streamlit** for the interface.
- Confirm whether all nine operational pages plus a future login design meet the capstone demonstration needs.
- Confirm whether the appointment calendar should prioritize month/week calendar or list view for the first UI milestone.
- Confirm that simulated calls and temporary local state are sufficient for the initial front-end demonstration.

## 13. Out of scope

Backend/API development, database schema and migrations, authentication/authorization enforcement, real customer data, external AI or speech services, telephony, sending reminders, call recording, compliance determinations, deployment, and production analytics are not part of this front-end design deliverable.
