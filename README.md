# 🌍 SAFARNOVA — Intelligent Travel Planner

### Backend Development & AI Engineering

\<p align="center">
&#x20; \*\*✈️ Plan. Discover. Experience.\*\*

An intelligent backend powering personalized travel planning.

\</p>

\<p align="center">
&#x20; ![Python]\([https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge\&logo=python\&logoColor=white))
&#x20; ![FastAPI]\([https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge\&logo=fastapi\&logoColor=white))
&#x20; ![LangChain]\([https://img.shields.io/badge/LangChain-AI-1C3C3C?style=for-the-badge](https://img.shields.io/badge/LangChain-AI-1C3C3C?style=for-the-badge))
&#x20; ![RAG]\([https://img.shields.io/badge/RAG-Enabled-8A2BE2?style=for-the-badge](https://img.shields.io/badge/RAG-Enabled-8A2BE2?style=for-the-badge))
&#x20; ![MCP]\([https://img.shields.io/badge/MCP-Integrated-FF8C00?style=for-the-badge](https://img.shields.io/badge/MCP-Integrated-FF8C00?style=for-the-badge))
\</p>

---

## 📌 1. Backend Project Overview

**Safarnova** is an intelligent travel-planning application developed as part of the Applied Artificial Intelligence project at Mundiapolis University.

This repository documents the **Backend implementation**: the API, business logic, database, AI services, RAG pipeline, MCP integration, and additional services developed to extend the application's capabilities.

The backend is designed to process travel requests, retrieve relevant information, coordinate AI tools, manage reservations, calculate budgets, and handle user-related operations.

### 🎯 Main Objectives

- Develop a structured and reliable REST API.
- Integrate an AI travel assistant.
- Implement a Retrieval-Augmented Generation (RAG) pipeline.
- Develop a custom MCP server.
- Manage travel-related business operations.
- Secure user data and reservation operations.
- Extend the application with additional automated services.

**Academic context:** Mundiapolis University — 3ACINFO
**Project version:** V5

---

## 🧩 2. Backend Scope

This documentation focuses exclusively on the Backend.

It describes the technical implementation, the functionalities developed, the additional features introduced beyond the initial project requirements, and the technologies used.

### 🔧 Backend Responsibilities

- REST API development with FastAPI.
- User authentication and access control.
- Database design and persistence.
- AI agent integration and orchestration.
- RAG document retrieval.
- Custom MCP server and tool integration.
- Destination, itinerary and budget management.
- Reservation management and validation.
- In-app notification management.
- Transactional email delivery.
- Automatic travel reminders.
- Destination image retrieval.

---

## 🚀 3. Core Functionalities — Project Requirements

The following functionalities implement the main travel-management and AI requirements of the project.

### 🤖 3.1 AI Travel Assistant

The backend provides an AI-powered assistant that processes natural-language travel requests.

Its capabilities include:

- Understanding travel-related questions.
- Maintaining conversational context.
- Suggesting destinations based on user preferences.
- Generating personalized travel recommendations.
- Identifying missing information and asking for clarification.
- Coordinating the appropriate AI tools.

### 🧠 3.2 Retrieval-Augmented Generation (RAG)

The RAG system enables the assistant to retrieve information from a dedicated travel-document corpus before generating an answer.

**Processing workflow:**

1. Travel documents are collected in the knowledge base.
2. Documents are processed and divided into passages.
3. Embeddings are generated.
4. Passages are indexed in ChromaDB.
5. User questions are converted into embeddings.
6. Relevant passages are retrieved through semantic search.
7. The language model generates an answer using the retrieved context.

**Implemented capabilities:**

- Semantic document retrieval.
- Context-based answer generation.
- Source references when available.
- Handling of questions not covered by the corpus.
- Document indexing and retrieval.

**Technologies:** LangChain, embeddings, ChromaDB and Gemini.

### 🔌 3.3 MCP — Model Context Protocol

A custom MCP server was developed to expose travel-management operations to the AI agent.

The MCP architecture separates the agent's reasoning from the execution of business operations.

| MCP Tool                 | Responsibility                        |
| ------------------------ | ------------------------------------- |
| `rechercher_offres`      | Search available travel offers.       |
| `consulter_voyages`      | Retrieve existing travel information. |
| `gerer_reservation`      | Manage simulated reservations.        |
| `calculer_budget_voyage` | Calculate travel budgets.             |

The MCP client discovers and invokes the tools exposed by the custom server.

### 📅 3.4 Itinerary Management

The backend supports travel itinerary operations:

- Generate structured travel itineraries.
- Organize travel activities by day.
- Save itinerary information.
- Retrieve existing travel information.
- Adapt recommendations to travel preferences.

### 💰 3.5 Budget Management

The budget service handles estimated travel costs.

- Calculate estimated trip expenses.
- Compare estimated costs with the user's budget.
- Identify budget differences.
- Support budget-related recommendations.

### 🧳 3.6 Reservation Management

The reservation service manages simulated travel reservations.

- Create reservations.
- Modify existing reservations.
- Cancel reservations.
- Validate reservation operations.
- Apply confirmation requirements before sensitive actions.

All reservation operations are simulated for academic demonstration purposes. No real payments or commercial bookings are processed.

---

## ⭐ 4. Additional Features Developed Beyond the Initial Requirements

This section highlights the additional backend functionalities developed to extend the original project scope.

These features go beyond the basic travel-planning, RAG, and MCP requirements and add automation, communication, and improved user experience.

### 🔔 4.1 Complete In-App Notification System

A dedicated notification system was developed to provide each user with personalized notifications stored in the database.

**Implemented features:**

- Notifications associated with individual users.
- Retrieval of notifications belonging to the authenticated user.
- Retrieval of unread notification count.
- Individual notification marking as read.
- Marking all notifications as read.
- User isolation to prevent access to another user's notifications.

**Available notification categories:**

| Type                    | Description                 |
| ----------------------- | --------------------------- |
| `reservation_confirmed` | Reservation confirmation    |
| `reservation_modified`  | Reservation modification    |
| `reservation_cancelled` | Reservation cancellation    |
| `travel_reminder`       | Upcoming departure reminder |

**Technical contribution:** Database model, notification service, API endpoints, user-specific access control and integration with reservation operations.

### 📧 4.2 Automated Email Notifications with Brevo

An email delivery service was integrated using **Brevo SMTP**.

The objective is to notify users by email when important travel events occur.

**Email notifications include:**

- Reservation confirmation.
- Reservation modification.
- Reservation cancellation.
- Upcoming departure reminders.

**Technical implementation:**

- SMTP integration with Brevo.
- Secure configuration through environment variables.
- Port 587 with STARTTLS.
- Centralized email sending service.
- Error handling for SMTP failures.
- Separation between database operations and email delivery.

A failed email delivery does not automatically roll back a reservation that has already been committed to the database.

### ⏰ 4.3 Automatic Travel Reminder Scheduler

A background scheduling mechanism was developed to automatically remind users about upcoming departures.

**How it works:**

1. The scheduler runs periodically.
2. It checks upcoming reservations.
3. It identifies eligible confirmed or modified reservations departing the following day.
4. It creates an in-app notification.
5. It sends an email reminder.
6. It records the processed reminder to prevent duplicate notifications.

**Technical implementation:**

- Integrated into the FastAPI application lifecycle.
- Automatic startup and clean shutdown.
- Periodic background execution.
- Asynchronous task management.
- Database marker to prevent duplicate reminders.
- Configurable activation through `TRAVEL_REMINDERS_ENABLED`.
- Configurable timezone through `APP_TIMEZONE`.
- Default timezone: `Africa/Casablanca`.

This feature automates a task that would otherwise require users to manually check their departure dates.

### 🖼️ 4.4 Destination Image Integration with Unsplash

An external image service was integrated through the **Unsplash API** to retrieve destination-related images.

**Implemented features:**

- Search images using destination names.
- Retrieve multiple images for a destination.
- Configure the number of returned images.
- Keep API credentials in environment variables.
- Centralize image retrieval in a dedicated backend service.

This integration enriches destination information with relevant visual resources without requiring locally stored image collections.

---

## 🏗️ 5. Technical Architecture

The backend is organized into specialized components that communicate through clearly defined responsibilities.

```text
                    🌐 API REQUEST
                          |
                          v
                    ⚡ FASTAPI
                          |
        +-----------------+------------------+
        |                 |                  |
        v                 v                  v
   🤖 AI AGENT       🗄️ DATABASE       🔔 NOTIFICATIONS
        |                                    |
        |                                    +------> 📧 BREVO
        |
        +--------------------------+
        |                          |
        v                          v
    🧠 RAG ENGINE              🔌 MCP CLIENT
        |                          |
        v                          v
   📚 TRAVEL CORPUS           🛠️ MCP SERVER
                                   |
                                   v
                          TRAVEL MANAGEMENT TOOLS

        ⏰ BACKGROUND SCHEDULER
                  |
                  v
        UPCOMING TRAVEL REMINDERS

        🖼️ IMAGE SERVICE
                  |
                  v
              UNSPLASH API
```

### Component Responsibilities

| Component            | Responsibility                                 |
| -------------------- | ---------------------------------------------- |
| FastAPI              | HTTP endpoints and application lifecycle.      |
| AI Agent             | Request interpretation and tool orchestration. |
| RAG Engine           | Semantic retrieval from travel documents.      |
| ChromaDB             | Vector storage and semantic search.            |
| MCP Client           | Discovery and invocation of MCP tools.         |
| MCP Server           | Exposure of travel-management operations.      |
| Database             | Persistent application data.                   |
| Notification Service | In-app notification management.                |
| Email Service        | Transactional email delivery through Brevo.    |
| Reminder Scheduler   | Automatic detection of upcoming departures.    |
| Image Service        | Destination image retrieval through Unsplash.  |

---

## 🧰 6. Technologies Used

| Technology   | Purpose                            |
| ------------ | ---------------------------------- |
| Python       | Main programming language          |
| FastAPI      | REST API development               |
| LangChain    | AI agent orchestration             |
| Gemini       | Language model integration         |
| RAG          | Document-based knowledge retrieval |
| ChromaDB     | Vector database                    |
| MCP          | AI tool integration protocol       |
| SQLAlchemy   | Database access                    |
| SQLite       | Local development database         |
| Unsplash API | Destination images                 |
| Brevo SMTP   | Email notifications                |
| Pytest       | Automated testing                  |

---

## 📁 7. Backend Project Structure

```text
3ACINFO-IA-V5-ABID-MARWA-BOUZERDA-ZEINEB/
│
├── README.md
│
└── backend/
    │
    ├── app/
    │   ├── main.py
    │   ├── config.py
    │   ├── db.py
    │   ├── errors.py
    │   ├── migrations.py
    │   ├── models.py
    │   ├── schemas.py
    │   ├── security.py
    │   │
    │   ├── routers/
    │   │   ├── account.py
    │   │   ├── assistant.py
    │   │   └── travel.py
    │   │
    │   └── services/
    │       ├── agent.py
    │       ├── budget.py
    │       ├── catalog.py
    │       ├── images.py
    │       ├── itineraries.py
    │       ├── notifications.py
    │       ├── prompts.py
    │       ├── rag.py
    │       ├── reservations.py
    │       └── travel_reminders.py
    │
    ├── data/
    │   ├── corpus/
    │   └── destinations.csv
    │
    ├── docs/
    │   ├── API.md
    │   ├── TESTS.md
    │   └── openapi.json
    │
    ├── mcp_server/
    │   └── server.py
    │
    ├── scripts/
    │   ├── build_index.py
    │   ├── create_database.py
    │   ├── import_real_data.py
    │   └── seed.py
    │
    ├── tests/
    │
    ├── requirements.txt
    └── .env.example
```

### Important Backend Modules

| File                               | Description                                       |
| ---------------------------------- | ------------------------------------------------- |
| `app/main.py`                      | FastAPI application initialization and lifecycle. |
| `app/config.py`                    | Environment variables and configuration.          |
| `app/db.py`                        | Database connection and sessions.                 |
| `app/models.py`                    | Database models.                                  |
| `app/security.py`                  | Authentication and access control.                |
| `app/routers/`                     | API endpoints.                                    |
| `app/services/agent.py`            | AI agent orchestration.                           |
| `app/services/rag.py`              | RAG retrieval and generation.                     |
| `app/services/reservations.py`     | Reservation business logic.                       |
| `app/services/notifications.py`    | In-app notifications and email workflows.         |
| `app/services/travel_reminders.py` | Automatic departure reminders.                    |
| `app/services/images.py`           | Unsplash integration.                             |
| `mcp_server/server.py`             | Custom MCP server.                                |
| `tests/`                           | Automated backend tests.                          |

---

## ⚙️ 8. Installation & Configuration

### Prerequisites

- Python 3.11 or later.
- Git.
- Visual Studio Code (recommended).

### Step 1 — Clone the repository

```bash
git clone https://github.com/Marwa-abid/3ACINFO-IA-V5-ABID-MARWA-BOUZERDA-ZEINEB.git

cd 3ACINFO-IA-V5-ABID-MARWA-BOUZERDA-ZEINEB
```

### Step 2 — Access the backend

```bash
cd backend
```

### Step 3 — Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 5 — Configure environment variables

Create a local `.env` file:

```powershell
Copy-Item .env.example .env
```

Configure the required API keys and settings in the local file.

⚠️ **Security:** Never commit `.env` or publish private API credentials on GitHub.

### Step 6 — Initialize the database

```bash
python scripts/create_database.py
```

### Step 7 — Build the RAG index

```bash
python scripts/build_index.py
```

---

## ▶️ 9. Running the Backend

From the `backend` directory, activate the virtual environment and execute:

```bash
uvicorn app.main:app --reload
```

The API will be available at:

| Resource    | URL                                                        |
| ----------- | ---------------------------------------------------------- |
| Backend API | [http://127.0.0.1:8000](http://127.0.0.1:8000)             |
| Swagger UI  | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)   |
| ReDoc       | [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) |

The custom MCP server is located in `backend/mcp_server/server.py`. Its execution and connection settings should follow the MCP configuration documented in the backend.

---

## 🧪 10. Automated Testing

The backend includes automated tests for its main services and business operations.

Run the test suite from the `backend` directory:

```bash
pytest -v
```

### Main Test Areas

| Test File                  | Purpose                                   |
| -------------------------- | ----------------------------------------- |
| `test_api.py`              | API behavior.                             |
| `test_agent_mcp.py`        | AI agent and MCP integration.             |
| `test_images.py`           | Destination image retrieval.              |
| `test_import.py`           | Data import operations.                   |
| `test_notifications.py`    | Notification behavior and user isolation. |
| `test_travel_reminders.py` | Automatic reminder logic.                 |

The previously reported full backend test run completed with **59 passing tests**. Run the suite again after any subsequent code changes to confirm the current result.

---

## 🔐 11. Security & Reliability

The backend includes safeguards to protect application data and business operations:

- Authentication and protected resources.
- User-specific data access.
- Input validation.
- Confirmation before sensitive reservation operations.
- Prevention of unauthorized reservation changes.
- Secure environment-variable configuration.
- Error handling for external services.
- Separation of email failures from committed database operations.
- Duplicate-reminder prevention.

**Important:** Reservations are simulated for academic demonstration purposes. The application does not process real payments or confirm commercial travel bookings.

---

## 📚 12. Technical Documentation

Additional technical resources are available in the repository:

| File                        | Description                        |
| --------------------------- | ---------------------------------- |
| `backend/README.md`         | Backend setup and documentation.   |
| `backend/docs/API.md`       | API documentation.                 |
| `backend/docs/TESTS.md`     | Testing documentation.             |
| `backend/docs/openapi.json` | OpenAPI specification.             |
| `backend/.env.example`      | Example environment configuration. |

---

## 🎓 13. Backend Contributions

The Backend development involved implementing the application's technical foundation, integrating AI services, and developing additional functionalities beyond the initial project requirements.

### Main Contributions

- FastAPI backend architecture and REST API.
- Database models and persistence.
- Authentication and protected resources.
- AI assistant and agent integration.
- RAG pipeline and semantic document retrieval.
- Custom MCP server and tool integration.
- Itinerary, budget and reservation services.
- Automated in-app notification system.
- Brevo SMTP email integration.
- Automatic travel reminder scheduler.
- Unsplash API integration for destination images.
- Backend tests and technical documentation.

### Additional Value Delivered

Beyond the core travel-planning requirements, the backend was extended with a complete communication and automation layer:

- Users can receive notifications inside the application.
- Important reservation events can trigger email notifications.
- Upcoming departures can trigger automatic reminders.
- Destination images can be retrieved from an external image service.
- Notification access is isolated by authenticated user.
- Duplicate reminder processing is prevented through database tracking.

These additions make the backend more complete by introducing automated communication, scheduled operations, and external service integration.

---

\<p align="center">   \*\*🌍 SAFARNOVA — BACKEND\*\*

*Intelligent services. Automated operations. Smarter travel.* ✈️

Mundiapolis University — 3ACINFO — V5

\</p>
