# 🌍 SAFARNOVA — Intelligent Travel Planner

<p align="center">
  <strong>✈️ Plan. Discover. Experience.</strong>
  <br/>
  Your intelligent companion for personalized travel planning.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/LangChain-AI-1C3C3C?style=for-the-badge" />
  <img src="https://img.shields.io/badge/RAG-Enabled-8A2BE2?style=for-the-badge" />
  <img src="https://img.shields.io/badge/MCP-Integrated-FF8C00?style=for-the-badge" />
</p>

---

## ✨ 1. About the Project

**Safarnova** is an intelligent travel-planning application designed to make organizing a trip easier, faster, and more personalized.

Instead of searching through multiple websites and manually organizing every detail, users can interact with an AI-powered travel assistant that understands their needs, explores travel information, suggests destinations, calculates budgets, and helps manage reservations.

The application combines Artificial Intelligence, Retrieval-Augmented Generation (RAG), and the Model Context Protocol (MCP) to provide contextual and action-oriented assistance.

🎯 **Main objective:** Build a smart travel assistant capable of understanding natural language, retrieving reliable information, and interacting with travel-management tools.

### 👥 Project Team

| Member | Role |
|---|---|
| Marwa Abid | Backend & AI Development |
| Zeineb Bouzerda | Project Development |

**Academic context:** Mundiapolis University — 3ACINFO  
**Project version:** V5

---

## 🚀 2. Key Features

### 🤖 AI Travel Assistant
- Understands natural-language travel requests.
- Maintains conversational context.
- Suggests destinations according to user preferences.
- Generates personalized travel recommendations.
- Asks for clarification when information is missing.

### 🧠 Retrieval-Augmented Generation (RAG)
- Retrieves information from a dedicated travel-document corpus.
- Uses semantic search to find relevant passages.
- Provides answers grounded in retrieved documents.
- Includes source references when available.
- Avoids inventing information when the corpus does not contain the answer.

### 🔌 MCP Integration
The application integrates a custom MCP server to expose travel-management tools to the AI agent.

The agent can discover and use tools to:
- Search available travel offers.
- Consult existing trips.
- Manage simulated reservations.
- Calculate travel budgets.

### 🗺️ Personalized Travel Planning
- Search destinations.
- Explore travel information.
- Generate day-by-day itineraries.
- Adapt recommendations to budget, interests, and travel preferences.

### 💰 Budget Management
- Calculate estimated trip costs.
- Compare estimated expenses with the user's budget.
- Suggest adjustments when the budget is exceeded.

### 📅 Reservation Management
- Create simulated reservations.
- Modify existing reservations.
- Cancel reservations.
- Require explicit confirmation before applying sensitive actions.

### 🔔 Notification System
- In-app notifications.
- Email notifications.
- Reservation confirmation and modification alerts.
- Cancellation notifications.
- Automatic reminders before departure.

### 🖼️ Destination Images
Destination images are retrieved through the Unsplash API to enrich the travel experience.

---

## 🏗️ 3. Technical Architecture

Safarnova is organized into several components that work together:

```text
                    👤 USER
                       |
                       v
              🌐 APPLICATION INTERFACE
                       |
                       v
                ⚡ FASTAPI BACKEND
                       |
          +------------+------------+
          |            |            |
          v            v            v
      🤖 AI AGENT    🗄️ DATABASE   🔔 NOTIFICATIONS
          |
          +----------------------+
          |                      |
          v                      v
      🧠 RAG ENGINE          🔌 MCP CLIENT
          |                      |
          v                      v
     📚 TRAVEL CORPUS       🛠️ MCP SERVER
                                 |
                                 v
                         TRAVEL MANAGEMENT TOOLS
```

### Component explanations

| Component | Responsibility |
|---|---|
| FastAPI | Exposes the backend API and handles requests. |
| AI Agent | Understands user requests and coordinates actions. |
| RAG Engine | Retrieves relevant information from travel documents. |
| Vector Database | Stores document embeddings for semantic retrieval. |
| MCP Client | Discovers and invokes MCP tools. |
| MCP Server | Exposes travel-management operations. |
| Database | Stores users, trips, reservations, and notifications. |
| Notification Service | Sends email and in-app notifications. |

---

## 🧰 4. Technologies Used

| Technology | Usage |
|---|---|
| Python | Main programming language |
| FastAPI | Backend API |
| LangChain | AI agent orchestration |
| Gemini | Language model integration |
| RAG | Document-based knowledge retrieval |
| ChromaDB | Vector database |
| MCP | Tool integration protocol |
| SQLAlchemy | Database access |
| SQLite | Local development database |
| Unsplash API | Destination images |
| Brevo | Email notifications |
| Pytest | Automated testing |

---

## 📁 5. Project Structure

```text
3ACINFO-IA-V5-ABID-MARWA-BOUZERDA-ZEINEB/
│
├── .gitignore
├── README.md
│
└── backend/
    │
    ├── app/
    │   ├── main.py
    │   ├── config.py
    │   ├── db.py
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
    │       ├── rag.py
    │       ├── budget.py
    │       ├── catalog.py
    │       ├── itineraries.py
    │       ├── reservations.py
    │       ├── notifications.py
    │       ├── travel_reminders.py
    │       └── images.py
    │
    ├── data/
    │   └── corpus/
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
    │   └── seed.py
    │
    ├── tests/
    │
    ├── requirements.txt
    └── .env.example
```

---

## ⚙️ 6. Installation & Configuration

### Prerequisites

Make sure you have installed:

- Python 3.11 or later
- Git
- Visual Studio Code (recommended)

### Step 1 — Clone the repository

```bash
git clone https://github.com/Marwa-abid/3ACINFO-IA-V5-ABID-MARWA-BOUZERDA-ZEINEB.git
cd 3ACINFO-IA-V5-ABID-MARWA-BOUZERDA-ZEINEB
```

### Step 2 — Create a virtual environment

```bash
cd backend

python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Configure environment variables

Create your local `.env` file from the example:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the API keys and settings required by the application.

⚠️ **Security:** Never commit your `.env` file or publish private API keys on GitHub.

### Step 5 — Initialize the database

```bash
python scripts/create_database.py
```

### Step 6 — Build the RAG index

```bash
python scripts/build_index.py
```

---

## ▶️ 7. Running the Application

From the `backend` directory, activate your virtual environment and run:

```bash
uvicorn app.main:app --reload
```

The API will be available at:

- **API:** http://127.0.0.1:8000
- **Swagger documentation:** http://127.0.0.1:8000/docs
- **ReDoc documentation:** http://127.0.0.1:8000/redoc

The custom MCP server is located in `backend/mcp_server/server.py`. Its execution and connection settings should follow the MCP configuration documented in the backend.

---

## 🧪 8. Testing

The project includes automated tests for important backend functionalities.

Run the test suite from the `backend` directory:

```bash
pytest -v
```

Tests cover areas such as:

- API behavior.
- AI agent and MCP integration.
- Image retrieval.
- Notifications.
- Travel reminders.
- Data import.

---

## 🔐 9. Security & Reliability

Safarnova includes several safeguards:

- Authentication and protected resources.
- User-specific data access.
- Validation of incoming requests.
- Confirmation before reservation operations.
- Protection against unauthorized reservation changes.
- Environment variables for sensitive configuration.
- Controlled handling of external service errors.

**Important:** Reservations are simulated for academic demonstration purposes. The application does not process real payments or confirm commercial travel bookings.

---

## 📚 10. Documentation

Additional technical documentation is available in the repository:

- `backend/README.md` — Backend-specific documentation.
- `backend/docs/API.md` — API documentation.
- `backend/docs/TESTS.md` — Testing documentation.
- `backend/docs/openapi.json` — OpenAPI specification.

---

## 🎓 11. Academic Project

**Safarnova** was developed as part of the Applied Artificial Intelligence project (3ACINFO — Version 5) at Mundiapolis University.

The project demonstrates the integration of:

- Large Language Models (LLMs).
- Retrieval-Augmented Generation (RAG).
- AI agents and tool orchestration.
- Model Context Protocol (MCP).
- Backend API development.
- Database management.
- Automated testing and software engineering practices.

---

<p align="center">
  <strong>🌍 SAFARNOVA</strong>
  <br/>
  <em>Discover more. Plan smarter. Travel better. ✈️</em>
</p>

