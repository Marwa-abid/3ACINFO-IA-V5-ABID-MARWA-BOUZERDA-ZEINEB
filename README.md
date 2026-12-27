# MarZeitrip — Backend

<p align="center">
  <strong>AI-Powered Travel Planning and Reservation Platform</strong>
</p>

<p align="center">
  Backend API • FastAPI • Python • SQLAlchemy • LangChain • MCP
</p>

---

## 1. Project Overview

MarZeitrip is an intelligent travel platform designed to simplify travel planning, destination discovery, reservation management, and personalized travel assistance.

The backend provides a REST API that connects the frontend application to the database, AI services, external APIs, and notification services.

Its main objective is to provide users with an intelligent travel assistant capable of understanding natural-language requests, finding relevant travel information, managing reservations, and keeping users informed through in-app notifications and emails.

### Main Features

- User authentication and account management.
- AI-powered conversational travel assistant.
- Travel planning and destination discovery.
- Travel offers and reservation management.
- Reservation creation, modification, and cancellation.
- Personalized notifications for each user.
- Transactional email notifications through Brevo.
- Automatic travel reminders before departure.
- Destination images provided by Unsplash.
- Multi-user data isolation.
- Persistent database storage.
- REST API documented with Swagger.
- Automated backend tests.

---

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI | REST API framework |
| Uvicorn | ASGI server |
| SQLAlchemy | Database ORM |
| Pydantic | Data validation and serialization |
| LangChain | AI agent orchestration |
| Gemini | Generative AI integration |
| MCP | External tool integration |
| Brevo SMTP | Transactional email delivery |
| Unsplash API | Destination photography |
| SQLite | Temporary database in tests |
| Pytest | Automated testing |

The exact database engine used in development or production is determined by the configured database connection.

---

## 3. Backend Architecture

The backend follows a modular architecture separating API routes, business logic, database access, AI services, and external integrations.

### Main Components

**API Layer**

Responsible for:
- Receiving HTTP requests.
- Authenticating users.
- Validating request data.
- Calling the appropriate services.
- Returning structured HTTP responses.

**Services Layer**

Contains the business logic for:
- Reservation management.
- Notification creation.
- Email delivery.
- Travel reminders.
- Destination image retrieval.
- Other travel-related operations.

**Database Layer**

Responsible for:
- Database connections.
- SQLAlchemy sessions.
- Models and relationships.
- Persistent storage.
- Database initialization and migrations.

**AI Layer**

Responsible for:
- Understanding natural-language requests.
- Managing conversational context.
- Planning travel-related actions.
- Interacting with external tools through MCP.
- Handling confirmation before executing actions.

### General Architecture

```text
                 FRONTEND
                     |
                     | HTTP / JSON
                     v
              FASTAPI BACKEND
                     |
          +----------+----------+
          |          |          |
          v          v          v
       ROUTES     SERVICES     AI AGENT
          |          |          |
          |          |          v
          |          |         MCP
          |          |
          +----------+----------+
                     |
                     v
                 DATABASE
                     |
          +----------+----------+
          |                     |
          v                     v
      NOTIFICATIONS        RESERVATIONS
          |
     +----+-----+
     |          |
     v          v
  IN-APP      BREVO
NOTIFICATIONS  EMAIL

External integrations:
- Gemini API
- Unsplash API
- Local MCP server started by the agent over stdio
```

---

## 4. Project Structure

The backend is organized into application modules, services, configuration, and tests.

Key backend source layout:

```text
backend/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── db.py
│   ├── models.py
│   ├── migrations.py
│   ├── routers/
│   │   ├── account.py
│   │   ├── assistant.py
│   │   └── travel.py
│   ├── services/
│   │   ├── agent.py
│   │   ├── budget.py
│   │   ├── catalog.py
│   │   ├── images.py
│   │   ├── itineraries.py
│   │   ├── notifications.py
│   │   ├── prompts.py
│   │   ├── rag.py
│   │   ├── reservations.py
│   │   └── travel_reminders.py
├── mcp_server/server.py
├── scripts/
│   ├── build_index.py
│   ├── create_database.py
│   ├── import_real_data.py
│   └── seed.py
├── data/corpus/
├── docs/openapi.json
├── storage/                 # runtime index and uploaded files
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_agent_mcp.py
│   ├── test_notifications.py
│   └── test_travel_reminders.py
│
├── .env.example
├── .gitignore
├── requirements.txt
├── test_gemini.py
└── README.md
```

The MCP server is launched by the assistant as a child process; it is not an HTTP API.

---

## 5. Installation and Setup

### 5.1 Prerequisites

Before running the backend, install:

- Python 3.10 or later, according to the project dependencies.
- pip.
- Git.
- Access to the required external API services.
- A configured database.

### 5.2 Clone the Repository

```bash
git clone <BACKEND_REPOSITORY_URL>
```

`<BACKEND_REPOSITORY_URL>` is a placeholder; replace it with the repository URL
provided to your team. It is not a literal shell argument.

Navigate to the backend directory:

```bash
cd backend
```

### 5.3 Create a Virtual Environment

Windows:

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 5.4 Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 6. Environment Configuration

The backend uses environment variables to manage application settings and external service credentials.

Create a `.env` file using `.env.example` as a reference.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Settings are loaded from `backend/.env` when `app.config` is imported. Process
environment variables take precedence over `.env`; restart the backend after changing
configuration.

### 6.1 Configuration Categories

`Settings` reads the following names (uppercase spelling is used in `.env`):

| Variable | Meaning | Code default / notes |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy connection URL | SQLite file at `backend/marzeitrip.db`; `.env.example` supplies a MySQL URL |
| `JWT_SECRET` | JWT signing secret | Empty by default; startup requires at least 32 characters |
| `JWT_HOURS` | JWT lifetime in hours | `12` |
| `GOOGLE_API_KEY` | Gemini API key | Empty; required for Gemini-backed operations |
| `GEMINI_MODEL` | Generative model | `gemini-3.5-flash-lite` if unset; `.env.example` explicitly sets `gemini-3.8-flash` |
| `EMBEDDINGS_PROVIDER` | RAG embedding provider | `gemini`; `.env.example` also documents `local` |
| `EMBEDDING_MODEL` | Gemini embedding model | `models/gemini-embedding-001` |
| `FRONTEND_ORIGINS` | Comma-separated CORS origins | `http://localhost:5173` |
| `STORAGE_DIR` | Upload and RAG-index directory | `backend/storage` |
| `SMTP_HOST` | SMTP server hostname | Empty |
| `SMTP_PORT` | SMTP server port | `587` |
| `SMTP_USERNAME` | SMTP login | Empty |
| `SMTP_PASSWORD` | SMTP password/key | Empty |
| `SMTP_FROM_EMAIL` | Sender address (falls back to SMTP username) | Empty |
| `SMTP_USE_TLS` | Use STARTTLS when SSL is disabled | `true` |
| `SMTP_USE_SSL` | Use implicit TLS | `false` |
| `UNSPLASH_ACCESS_KEY` | Unsplash API access key | Empty |
| `APP_TIMEZONE` | IANA timezone used for reminder dates | `Africa/Casablanca` |
| `TRAVEL_REMINDERS_ENABLED` | Start the automatic reminder scheduler | `true` |

For Brevo, configure the SMTP variables with the values appropriate to the account.
The sender should be verified in Brevo. Do not put credentials in frontend code.

The MCP server does not require a separate user-configured MCP URL. The agent starts
`mcp_server.server` over stdio and supplies `MARZEI_USER_ID` and `DATABASE_URL` to that
child process for the authenticated session.

`TEST_DATABASE_URL` is read only by `tests/conftest.py` to override the temporary
SQLite test database. It is not an application setting.

### 6.2 Security Recommendations

- Never commit `.env` to Git.
- Never expose API keys in frontend code.
- Never share SMTP credentials.
- Never place private credentials in README examples.
- Use environment variables for all sensitive configuration.
- Rotate credentials if they are accidentally exposed.
- Use HTTPS in production.
- Restrict CORS to trusted frontend origins in production.

---

## 7. Running the Backend

Start the FastAPI application from the backend directory:

```powershell
python -m uvicorn app.main:app --reload --log-level debug
```

If the RAG index must be created or rebuilt, run this from `backend/` after
configuring the embedding provider and supplying the corpus:

```powershell
python -m scripts.build_index
```

Default development address:

```text
http://127.0.0.1:8000
```

### API Documentation

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

ReDoc:

```text
http://127.0.0.1:8000/redoc
```

OpenAPI specification:

```text
http://127.0.0.1:8000/openapi.json
```

Swagger is the reference for the exact request schemas, response schemas, available endpoints, and authentication requirements.

---

## 8. API Integration Guide for the Frontend

This section explains how the frontend should communicate with the backend.

### 8.1 Base URL

Development:

```javascript
const API_BASE_URL = "http://127.0.0.1:8000";
```

For production, replace this URL with the deployed backend address.

### 8.2 HTTP Communication

The frontend communicates with the backend using HTTP requests and JSON.

HTTP methods currently used by the backend:

| Method | Purpose |
|---|---|
| GET | Retrieve information |
| POST | Create or execute an operation |
| PUT | Replace a resource or update offer availability |
| PATCH | Modify an existing resource |

There are currently no `DELETE` API routes and no endpoint returns `204 No Content`.

### 8.3 Authentication

Protected endpoints use the authenticated user context.

When an endpoint requires authentication, include the JWT access token in the Authorization header.

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Example:

```javascript
const response = await fetch(
  `${API_BASE_URL}/notifications`,
  {
    method: "GET",
    headers: {
      "Authorization": `Bearer ${token}`,
      "Content-Type": "application/json"
    }
  }
);
```

The backend identifies the authenticated user from the token.

The frontend must not send another user's ID to determine whose private data should be returned.

### 8.4 Error Handling

The frontend should handle HTTP errors appropriately.

Common HTTP status codes:

| Status | Meaning |
|---|---|
| 200 | Request successful |
| 201 | Resource created |
| 400 | Business-rule error (default `BusinessError` status) |
| 401 | Missing/invalid authentication |
| 403 | Role or permission denied |
| 404 | Resource not found |
| 409 | Confirmation required or conflicting state |
| 413 | Uploaded document exceeds the size limit |
| 422 | Request validation error |
| 502 | External image service error |
| 503 | Database, RAG index, or AI service unavailable |
| 500 | Unexpected unhandled server error |

Business and request-validation errors use `{"error": "<code>", "message": "<text>"}`.
Some authentication errors raised by FastAPI's OAuth2 dependency use FastAPI's
`detail` response instead. Success codes are endpoint-specific; Swagger/OpenAPI is
the authoritative contract.

---

## 9. API Endpoints

The API has no `/api` prefix. Use the following current route inventory; Swagger at
`/docs` and `/openapi.json` remains the generated source of truth.

### 9.1 Authentication, Profile, and Notifications

| Method | Path | Access | Request / response |
|---|---|---|---|
| POST | `/auth/register` | Public | JSON `RegisterIn`; `201`, public user |
| POST | `/auth/login` | Public | Form fields `username` (email) and `password`; access token and public user |
| GET | `/me` | Bearer token | Public user |
| GET | `/me/preferences` | Bearer token | `PreferenceIn` JSON |
| PUT | `/me/preferences` | Bearer token | `PreferenceIn` JSON; returns the saved preference |
| GET | `/notifications?unread_only=false` | Bearer token | Latest 50 own notifications; set `true` to filter unread |
| GET | `/notifications/unread-count` | Bearer token | `{"count": number}` |
| POST | `/notifications/{notification_id}/read` | Bearer token | `{"ok": true}`; another user's notification returns 404 |
| POST | `/notifications/read-all` | Bearer token | `{"ok": true, "updated": number}` |
| GET | `/admin/users` | Admin | Array of public users |
| PATCH | `/admin/users/{user_id}` | Admin | `UserAdminIn`; returns public user |
| GET | `/admin/agent-logs?limit=100` | Admin | Agent log array; requested limit is capped at 500 |

The public-user object is `{"id", "email", "full_name", "role", "active"}`; it never
contains the password hash. `role` is `voyageur`, `conseiller`, or `admin`.

`POST /auth/login` uses `application/x-www-form-urlencoded`, not JSON:

```javascript
const form = new URLSearchParams({ username: email, password });
const response = await fetch(`${API_BASE_URL}/auth/login`, {
  method: "POST",
  headers: { "Content-Type": "application/x-www-form-urlencoded" },
  body: form
});
const { access_token, token_type, user } = await response.json();
```

Send the returned token as `Authorization: Bearer ${access_token}` on protected
requests. There is no server-side logout route; discard the token in the client.

### 9.2 Destinations, Images, Offers, and Budget

| Method | Path | Access | Request / response |
|---|---|---|---|
| GET | `/destinations` | Public | Query: `q`, `country`, `season`, `trip_type`, `days`, `with_offers`, `limit` (1-200, default 50), `offset`; array of destinations |
| POST | `/destinations` | Admin | JSON `DestinationIn`; `201`, destination |
| GET | `/destinations/{destination}/images?limit=6` | Bearer token | `limit` 1-12; `{"destination": string, "images": Image[]}` |
| POST | `/destinations/images/{photo_id}/use` | Bearer token | JSON `{"download_location": string}`; `{"ok": true}` |
| GET | `/offers` | Public | Query: `type`, `destination`, `start_date`, `end_date`, `travelers` (default 1), `max_price`, `accessible` (default false), `limit` (1-200, default 50); array of offers |
| POST | `/offers` | Conseiller or admin | JSON `OfferIn`; `201`, offer plus `voyageurs_notifies` |
| PUT | `/offers/{offer_id}` | Conseiller or admin | JSON `OfferIn` with `confirm: true`; updated offer |
| PUT | `/offers/{offer_id}/availability` | Conseiller or admin | JSON `CapacityIn` with `confirm: true`; `{"day", "capacity", "booked"}` |
| POST | `/budget` | Bearer token | JSON `BudgetIn`; `{"lignes", "total_mad", "par_personne_mad"}` and, if supplied, budget comparison fields |

Destination objects contain `id`, `name`, `country`, `lat`, `lon`, `iata`, `seasons`,
`trip_types`, `ideal_days`, and `description`.

Offer objects contain `id`, `reference`, `type`, `nom`, `destination`, `depart`,
`mode`, `prix_mad`, `personnes_par_chambre`, `capacite`, `accessible`, `description`,
`source`, `prix_simule`, and `active`. When `start_date` is supplied, search results
also contain `disponible`, `restant`, and `total_mad`. Offer `type` is one of
`hebergement`, `transport`, or `activite`.

An image object contains `url`, `description`, `source`, `source_url`,
`photographer`, `photo_id`, `photographer_url`, `unsplash_url`, and
`download_location`. After the user chooses an image, send its returned
`photo_id` and `download_location` to the `/use` route so the backend can report
the selection to Unsplash.

### 9.3 Itineraries and Reservations

| Method | Path | Access | Request / response |
|---|---|---|---|
| GET | `/itineraries` | Bearer token | Optional `user_id`; array of itineraries |
| GET | `/itineraries/{itinerary_id}` | Bearer token | One itinerary |
| POST | `/itineraries` | Bearer token | JSON `ItineraryIn`; `201`, saved itinerary |
| PUT | `/itineraries/{itinerary_id}?confirm=true` | Bearer token | JSON `ItineraryIn`; confirmation is a query parameter |
| GET | `/reservations` | Bearer token | Optional `user_id` and `status`; array of reservations |
| POST | `/reservations` | Bearer token | JSON `ReservationIn` with `confirm: true`; `201`, reservation |
| GET | `/reservations/{reference}/cancellation-fees` | Bearer token | Cancellation quote |
| PATCH | `/reservations/{reference}` | Bearer token | JSON `ReservationUpdate` with `confirm: true`; updated reservation |
| POST | `/reservations/{reference}/cancel` | Bearer token | JSON `{"confirm": true}`; cancelled reservation |

Travellers can only list their own itineraries and reservations, and can only read
their own itinerary details; staff may use `user_id` to scope list queries.
Reservation responses contain `reference`, `offre`,
`nom`, `type`, `destination`, `debut`, `fin`, `voyageurs`, `montant_mad`, `frais_mad`,
`statut`, and `user_id`. Status values used by the backend are `option`, `confirmee`,
`modifiee`, and `annulee`.

Cancellation quotes contain `reference`, `jours_avant_depart`, `tardive`,
`frais_mad`, and `regle`. Itineraries contain `id`, `titre`, `destination`, `debut`,
`fin`, `voyageurs`, `budget_mad`, and `etapes`; each step has `jour`, `etape`,
`activite`, `duree`, `cout_estime_mad`, and `source`.

Reservation creation, modification, cancellation, offer update, and availability
update require explicit confirmation. `confirm` is a JSON body field except for
itinerary replacement, where it is a query parameter. `as_option: true` creates an
option rather than a confirmed reservation. Do not display a proposed or pending
assistant action as completed before it succeeds.

### 9.4 Assistant, Conversations, Search, and Documents

| Method | Path | Access | Request / response |
|---|---|---|---|
| POST | `/assistant/chat` | Bearer token | JSON `ChatIn`; assistant reply |
| POST | `/assistant/plan` | Bearer token | JSON `PlanIn`; assistant reply |
| POST | `/assistant/suggest-destinations` | Bearer token | JSON `SuggestIn`; `{"answer": string}` |
| POST | `/assistant/explain-conditions` | Bearer token | JSON `QuestionIn`; `{"answer": string, "sources": string[]}` |
| POST | `/assistant/actions/{action_id}/{decision}` | Bearer token | `decision` is `confirm` or `reject`; `{"answer", "status"}` |
| GET | `/conversations` | Bearer token | Own conversations: `id`, `title`, `created_at` |
| GET | `/conversations/{conversation_id}` | Bearer token | Messages with `role`, `content`, `sources`, `tool_calls`, `created_at` |
| GET | `/search?q=...&destination=...` | Bearer token | RAG search result array |
| GET | `/documents` | Admin | Document metadata array |
| POST | `/documents` | Admin | Multipart form field `file`; `201`, `{"filename": string}` |
| POST | `/documents/reindex` | Admin | Rebuilds the RAG index; returns indexed document metadata |

The chat and plan reply contains `answer`, `sources`, `tool_calls`, `pending_action`,
`images`, and `conversation_id`. Each `tool_calls` entry contains `outil`,
`arguments`, `succes`, and `resultat`. `pending_action` is `null` or an object with
`id`, `summary`, and `status`. Each image uses the image shape documented in section 9.2.
A pending action is not executed until the user confirms it. The action decision
route returns `answer` and the resulting `status`.

RAG search results contain the indexed chunk fields (`document`, `page`, `section`,
`text`, destination/theme metadata, and `score`). Document reindex results contain
`filename`, `meta`, and `chunks`.

The MCP tools are an internal stdio integration, not REST endpoints. The current
server exposes `rechercher_offres`, `consulter_voyages`, and `gerer_reservation`;
the agent starts it with the authenticated user identity.

### 9.5 Health

`GET /health` is public and returns `{"status": "ok"}`.

### 9.6 JSON Request Contracts

The following field names and constraints match the request schemas used by the
routes. Dates are ISO-8601 calendar dates (`YYYY-MM-DD`).

| Schema | Fields |
|---|---|
| `RegisterIn` | `email` (email format, max 190), `full_name` (2-120), `password` (8-72) |
| `PreferenceIn` | `interests: string[]` (default `[]`), `pace: "calme" \| "modéré" \| "intense"` (default `"modéré"`), `budget: number \| null` (default `null`, >=0), `accessibility` (default empty, max 255), `favorite_destinations: string[]` (default `[]`) |
| `UserAdminIn` | Optional `role: "voyageur" \| "conseiller" \| "admin"` and `active: boolean` |
| `DestinationIn` | `name` (2-120), `country` (2-80), `lat` (-90 to 90, default 0), `lon` (-180 to 180, default 0), `iata` (max 4, default empty), `seasons` (default empty), `trip_types` (default empty), `ideal_days` (1-60, default 3), `description` (default empty) |
| `OfferIn` | `reference` (3-20), `type: "hebergement" \| "transport" \| "activite"`, `name` (2-200), `destination`, `origin` (default empty), `mode: "" \| "vol" \| "train"`, `price` (>0), `max_persons` (1-10, default 1), `capacity` (0-1000, default 10), `accessible` (default false), `description` (default empty), `active` (default true), `confirm` (default false) |
| `CapacityIn` | `day`, `capacity` (0-1000), `confirm` (default false) |
| `BudgetIn` | `offers: string[]`, `travelers` (1-20), `start_date`, `end_date`, optional `budget` |
| `ItineraryIn` | `destination`, `titre` (max 200), `start_date`, `end_date`, `travelers` (1-20, default 1), optional `budget` (>=0), `steps` (at least one) |
| `StepIn` | `day` (>=1), `activity` (2-255), `duration` (max 50), `estimated_cost` (>=0), `source` (min 3, max 255) |
| `ReservationIn` | `offer`, `start_date`, `end_date`, `travelers` (1-20), `as_option` (default false), `confirm` (default false) |
| `ReservationUpdate` | Optional `start_date`, `end_date`, `travelers` (1-20), `confirm` (default false) |
| `Confirm` | `confirm: boolean` (default false) |
| `ChatIn` | `message` (1-4000), optional `conversation_id` |
| `PlanIn` | `destination`, `origin` (default `"Casablanca"`), `start_date`, `end_date`, `travelers` (1-20, default 1), `budget` (>0) |
| `SuggestIn` | `wish` (3-1000), `duration` (1-60, default 3), optional `budget` |
| `QuestionIn` | `question` (3-1000) |

For example, a confirmed reservation request is:

```json
{
  "offer": "HTL-01",
  "start_date": "2027-05-10",
  "end_date": "2027-05-13",
  "travelers": 2,
  "as_option": false,
  "confirm": true
}
```

For a cancellation, send `{"confirm": true}`. For `POST /destinations/images/{photo_id}/use`,
the JSON body is `{"download_location": "<value returned with the selected image>"}`.

### 9.7 Principal Response Shapes

- **Notification list:** array of `{"id", "title", "body", "type", "read", "created_at"}`.
- **Offer search:** array of offer objects described in section 9.2; price and capacity
  fields are simulated catalogue values.
- **Budget:** `{"lignes": [{"reference", "nom", "montant_mad"}], "total_mad",
  "par_personne_mad"}`; when `budget` is provided it also contains `budget_mad`,
  `ecart_mad`, and `depassement`.
- **Itinerary:** `{"id", "titre", "destination", "debut", "fin", "voyageurs",
  "budget_mad", "etapes"}`.
- **Chat/plan:** `{"answer", "sources", "tool_calls", "pending_action", "images",
  "conversation_id"}`. `tool_calls` and `images` are arrays; `pending_action` is
  `null` or `{"id", "summary", "status"}`.
- **Conversation history:** array of messages with `role`, `content`, `sources`,
  `tool_calls`, and `created_at`.
- **RAG search:** array of indexed chunks with `document`, `page`, `section`, `text`,
  `destination`, `theme`, `public`, `saison`, `date_maj`, `source`, and `score`.
- **Document list:** array of `id`, `filename`, `meta`, `chunks`, and `uploaded_at`.
- **Admin agent logs:** array of `user_id`, `tool`, `arguments`, `result`, `success`,
  and `created_at`.

Responses use FastAPI JSON serialization; date and datetime values are serialized
as strings. For fields not enumerated above, inspect the generated OpenAPI schema.

---

## 10. Notification System

MarZeitrip includes an in-app notification system and an email notification service.

### 10.1 In-App Notifications

Each notification is associated with a specific user through `user_id`.

The backend ensures that:

- Users only retrieve their own notifications.
- Users only retrieve their own unread count.
- Users cannot mark another user's notifications as read.
- Users can mark one of their own notifications with
  `POST /notifications/{notification_id}/read`.
- `POST /notifications/read-all` marks only the authenticated user's unread rows.
- Notifications remain stored in the database.
- Notification history persists across backend restarts when the configured database is persistent.

### 10.2 Reservation Notifications

The following events generate notifications after successful operations:

| Event | Notification type |
|---|---|
| Reservation confirmed | `reservation_confirmed` |
| Reservation modified | `reservation_modified` |
| Reservation cancelled | `reservation_cancelled` |

Notifications are created only after the corresponding operation succeeds.

Pending or rejected actions must not generate success notifications.

### 10.3 Email Notifications

MarZeitrip uses Brevo SMTP to send transactional emails.

Email recipients are obtained from the account associated with the notification.

The backend must not use a hardcoded recipient address.

Email sending failures are handled separately from the reservation transaction so that an SMTP failure does not undo an already confirmed reservation.

### 10.4 Frontend Notification Interface

The frontend should provide a Notifications section containing:

- Notification list.
- Unread notification indicator.
- Unread notification counter.
- Read/unread status.
- Mark all as read action.
- Appropriate loading and error states.

Recommended interaction flow:

```text
User logs in
     |
     v
Retrieve unread count
     |
     v
Display notification badge
     |
     v
User opens Notifications
     |
     v
Retrieve notification list
     |
     v
Display notifications
     |
     v
User marks notifications as read
     |
     v
Refresh unread count
```

The frontend should refresh notification data after relevant user actions and avoid unnecessary repeated API requests.

---

## 11. Automatic Travel Reminders

MarZeitrip includes an automatic travel reminder service.

### 11.1 Purpose

The reminder system informs users about upcoming trips before their departure.

The scheduler checks reservations every 60 seconds; its first check occurs after
the first interval.

### 11.2 Reminder Schedule

The reminder is generated one day before the reservation departure date.

Example:

```text
Departure date: 15 January

Reminder date: 14 January
```

The scheduler uses the configured application timezone.

Default:

```env
APP_TIMEZONE=Africa/Casablanca
```

### 11.3 Eligible Reservations

The reminder service processes reservations with the supported confirmed statuses:

- `confirmee`
- `modifiee`

Cancelled reservations and reservations that are not confirmed are excluded.

### 11.4 Reminder Processing

For each eligible reservation:

1. The backend detects the upcoming departure.
2. It identifies the reservation owner.
3. It creates an in-app notification.
4. It records a persistent reminder marker.
5. It sends an email using the existing notification service.

### 11.5 Duplicate Prevention

A persistent unique marker is stored for each processed reservation.

This prevents the same reservation from generating multiple reminders during repeated scheduler executions.

The implementation also includes protection against simultaneous executions.

### 11.6 Scheduler Lifecycle

The scheduler starts with the FastAPI application lifecycle and stops when the application shuts down.

The reminder system can be controlled through:

```env
TRAVEL_REMINDERS_ENABLED=true
```

Set `TRAVEL_REMINDERS_ENABLED=false` to prevent scheduler startup. The setting is
read at application startup, so restart the backend after changing it.

Automatic reminders are processed in the backend without requiring frontend intervention.

### 11.7 Email Retry Limitation

The current implementation records the reminder marker even if SMTP delivery fails.

There is no automatic retry mechanism for failed reminder emails in the current implementation.

The in-app notification remains available.

---

## 12. Unsplash Integration

MarZeitrip uses the Unsplash API to retrieve destination photography.

### Main Responsibilities

- Retrieve images associated with destinations.
- Provide image URLs to the frontend.
- Support destination image presentation.
- Avoid hardcoded image collections.

### Configuration

```env
UNSPLASH_ACCESS_KEY=<YOUR_ACCESS_KEY>
```

### Important Integration Rules

- Use the image URLs returned by the backend.
- Preserve the required Unsplash attribution.
- Follow Unsplash API usage requirements.
- Do not expose private credentials in frontend code.
- Do not use the Unsplash Secret Key in the frontend.

The backend sends Unsplash API requests using the configured Access Key. The
current code does not implement a separate Demo-mode switch.

---

## 13. Database and Persistence

The backend uses SQLAlchemy to manage database interactions.

The database stores application information such as:

- User accounts.
- Reservations.
- Notifications.
- Travel reminder markers.
- Other application entities.

### Database Initialization

The backend initializes missing tables during application startup.

The startup path calls SQLAlchemy `create_all` and then the additive
`migrate_notifications` migration, which adds the `type` column to a legacy
notifications table when it is absent.

The reminder feature adds a `travel_reminders` table whose `reservation_id` is
the primary key. This is additive and does not alter existing reservation or
notification rows.

Existing application data is not intentionally deleted or reset by this migration.

### Important Production Recommendations

- Use a persistent database.
- Configure regular backups.
- Protect database credentials.
- Avoid using temporary SQLite databases in production.
- Test migrations before applying them to production.
- Monitor database errors and connection failures.

---

## 14. Testing

The backend uses Pytest for automated testing.

The reported full backend test suite currently contains:

```text
59 passed
0 failed
```

These tests use temporary SQLite databases and simulated external services where appropriate.

No real transactional emails are sent during the automated tests.

### Run All Tests

```bash
python -m pytest -q
```

For more detailed output:

```bash
python -m pytest -v
```

### Run a Specific Test File

```bash
python -m pytest tests/test_notifications.py -v
```

```bash
python -m pytest tests/test_travel_reminders.py -v
```

```bash
python -m pytest tests/test_agent_mcp.py -v
```

```bash
python -m pytest tests/test_api.py -v
```

### Main Tested Scenarios

**Reservations**
- Successful reservation creation.
- Successful reservation modification.
- Successful reservation cancellation.
- Rejection of unconfirmed operations.
- Failed business operations.

**Notifications**
- Notification creation.
- Email sending through simulated SMTP.
- User-specific notification retrieval.
- Unread notification count.
- Individual read status.
- Mark all as read.
- Prevention of cross-user access.
- Notification persistence.
- Database migration.

**Travel Reminders**
- Reminder generated before departure.
- Cancelled reservations excluded.
- Past reservations excluded.
- Duplicate prevention.
- Multiple users.
- SMTP failure handling.
- Concurrent execution protection.
- Timezone handling.
- Additive database migration.

The number of passing tests should be updated whenever the test suite changes.

---

## 15. Frontend Integration Checklist

This section is intended for frontend developers integrating MarZeitrip with the backend.

### Connection

- [ ] Configure the backend base URL.
- [ ] Verify the backend is running.
- [ ] Test API connectivity.
- [ ] Review Swagger documentation.
- [ ] Configure the appropriate CORS origins.

### Authentication

- [ ] Integrate the login flow.
- [ ] Send login credentials as `application/x-www-form-urlencoded` fields `username` and `password`.
- [ ] Store the access token securely.
- [ ] Send the Bearer token to protected endpoints.
- [ ] Handle expired or invalid tokens.
- [ ] Clear the session after logout.

### User Account

- [ ] Integrate user registration.
- [ ] Integrate account information.
- [ ] Display the authenticated user information.
- [ ] Use the account email managed by the backend.

### AI Assistant

- [ ] Connect the assistant endpoints.
- [ ] Display conversation messages.
- [ ] Handle loading states.
- [ ] Display suggested actions.
- [ ] Request user confirmation when necessary.
- [ ] Display the result returned by the backend.

### Reservations

- [ ] Retrieve available travel information.
- [ ] Display reservation details.
- [ ] Support reservation creation.
- [ ] Support reservation modification.
- [ ] Support reservation cancellation.
- [ ] Distinguish pending actions from completed operations.
- [ ] Refresh relevant data after successful operations.

### Notifications

- [ ] Retrieve the user's notifications.
- [ ] Display unread notification count.
- [ ] Display notification details.
- [ ] Filter unread notifications.
- [ ] Mark an individual notification as read with `POST /notifications/{notification_id}/read`.
- [ ] Mark all notifications as read.
- [ ] Refresh the unread counter.
- [ ] Handle API errors and loading states.

### Destination Images

- [ ] Retrieve images from the backend.
- [ ] Display returned image URLs.
- [ ] Preserve attribution information.
- [ ] Handle missing images.

### General Integration

- [ ] Handle HTTP status codes.
- [ ] Validate API responses.
- [ ] Handle network failures.
- [ ] Avoid hardcoding private API keys.
- [ ] Test the complete user journey.

---

## 16. Security Considerations

Security is an important part of the backend architecture.

The frontend and backend must follow these principles:

- Protected endpoints require authentication.
- User-specific resources must be scoped to the authenticated account.
- JWT tokens must be transmitted securely.
- External service credentials must remain server-side.
- SMTP credentials must never be exposed.
- CORS should be restricted in production.
- User input must be validated.
- Reservation actions must require the appropriate confirmation.
- Error messages should not expose sensitive internal information.

---

## 17. Troubleshooting

### Backend Does Not Start

Check:

- Python version.
- Virtual environment activation.
- Dependency installation.
- `.env` configuration.
- Database connection.
- Application logs.

### Authentication Errors

Check:

- Token validity.
- Authorization header.
- Token expiration.
- Correct API endpoint.

### Email Not Received

Check:

- SMTP configuration.
- Brevo sender verification.
- Brevo transactional email logs.
- Recipient email address.
- SMTP authentication.
- Authorized IP configuration.

An SMTP submission being accepted does not necessarily guarantee final email delivery.

### Images Not Displayed

Check:

- Unsplash Access Key.
- API response.
- Network connectivity.
- Returned image URL.
- Unsplash request limits.

### Travel Reminders Not Generated

Check:

- `TRAVEL_REMINDERS_ENABLED`.
- `APP_TIMEZONE`.
- Reservation status.
- Departure date.
- Scheduler startup logs.
- Existing reminder marker.

---

## 18. Development Guidelines

When extending the backend:

1. Preserve the existing modular architecture.
2. Keep business logic inside the appropriate service modules.
3. Use Pydantic schemas for request and response validation.
4. Use SQLAlchemy for database access.
5. Associate user-specific data with the authenticated account.
6. Never hardcode external service credentials.
7. Avoid sending notifications before an operation succeeds.
8. Preserve existing database records during migrations.
9. Add automated tests for new functionality.
10. Avoid unnecessary modifications to unrelated modules.

Every new API endpoint should be documented in Swagger and included in the frontend integration documentation.

---

## 19. Current Backend Status

The following summarizes the backend implementation reported during development.

| Component | Status |
|---|---|
| FastAPI REST API | Implemented |
| User authentication | Implemented |
| AI travel assistant | Implemented |
| Reservation management | Implemented |
| In-app notifications | Implemented |
| Brevo email integration | Implemented; delivery depends on runtime SMTP configuration |
| Unsplash integration | Implemented |
| User notification isolation | Tested |
| Automatic travel reminders | Implemented |
| Reminder duplicate prevention | Implemented |
| Database persistence | Implemented |
| Automated tests | 59 passed, 0 failed in the reported run |

The actual deployment configuration and live environment must be validated separately.

---

## 20. Useful Resources

| Resource | Address |
|---|---|
| Local API | `http://127.0.0.1:8000` |
| Swagger UI | `http://127.0.0.1:8000/docs` |
| ReDoc | `http://127.0.0.1:8000/redoc` |
| OpenAPI JSON | `http://127.0.0.1:8000/openapi.json` |
| FastAPI Documentation | https://fastapi.tiangolo.com/ |
| SQLAlchemy Documentation | https://docs.sqlalchemy.org/ |
| Pydantic Documentation | https://docs.pydantic.dev/ |
| LangChain Documentation | https://python.langchain.com/ |
| Unsplash API Documentation | https://unsplash.com/documentation |
| Brevo Documentation | https://developers.brevo.com/ |

---

## 21. Project Objective

MarZeitrip aims to provide a complete and intelligent travel experience by combining conversational AI, travel planning, reservation management, external travel services, and personalized notifications.

The backend acts as the central service layer connecting the frontend to the application's data, business logic, AI capabilities, and external integrations.

This documentation is intended to help developers understand, run, maintain, test, and integrate the MarZeitrip backend efficiently.

---

**MarZeitrip Backend — Technical Documentation**

*End of documentation.*