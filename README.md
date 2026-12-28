## 🖥️ Frontend (MarZeitrip)

**Réalisé par Zeineb BOUZERDA.** L’interface web de Safarnova est présentée sous le nom **MarZeitrip**. Elle communique uniquement avec l’API FastAPI, en HTTP/JSON.

**Technologies :** React 18, Vite 5, lucide-react, CSS natif et un globe 3D écrit en React.

### Architecture

```mermaid
flowchart LR
    U["👤 Utilisateur"] --> F["⚛️ Frontend React + Vite<br/>port 5173"]
    F -->|"HTTP / JSON"| A["⚡ API FastAPI<br/>port 8000<br/>JWT, rôles, règles métier"]
    A --> G["🤖 Agent LangChain + Gemini"]
    A --> D[("🗄️ SQLite / MySQL")]
    A --> S["📧 Brevo · 🖼️ Unsplash"]
    G --> R["📚 RAG / FAISS"]
    G --> C["🔌 Client MCP"]
    C --> M["🛠️ Serveur MCP"]
    M --> D
```

### Navigation

```mermaid
flowchart TD
    L["Connexion / Création de compte"] --> H["Accueil"]
    H --> DE["Destinations"]
    H --> V["Mes voyages"]
    H --> AS["Assistant IA"]
    H --> N["Notifications"]
    H --> P["Profil"]
    H -.->|"administrateur"| DO["Documents"]
    DE --> O["Offres et réservation simulée"]
    V --> R["Réservations et annulation"]
    V --> I["Itinéraire jour par jour"]
    V --> B["Calculateur de budget"]
```

### Cas d’utilisation

```mermaid
flowchart LR
    VO["🧳 Voyageur"] --> U1(["Rechercher une destination"])
    VO --> U2(["Dialoguer avec l’assistant"])
    VO --> U3(["Réserver ou annuler"])
    VO --> U4(["Consulter ses voyages"])
    CO["🧑‍💼 Conseiller"] --> U5(["Suivre les dossiers"])
    CO --> U6(["Ajuster les capacités"])
    AD["🛡️ Administrateur"] --> U7(["Importer et réindexer les documents"])
```

### Réservation via l’assistant

Aucune écriture n’est exécutée sans confirmation.

```mermaid
sequenceDiagram
    actor U as Voyageur
    participant F as Frontend
    participant A as API FastAPI
    participant G as Agent IA
    participant M as Serveur MCP
    participant D as Base de données
    U->>F: Demande une réservation
    F->>A: Envoie le message
    A->>G: Transmet la demande
    G->>A: Propose une action en attente
    A-->>F: Résumé et montant
    F-->>U: Demande de confirmation
    U->>F: Confirme
    F->>A: Confirmation
    A->>M: Appelle gerer_reservation
    M->>D: Enregistre la réservation
    A-->>F: Numéro et statut
```

### Fonctionnalités détaillées

| Page | Détails |
|---|---|
| Connexion | Connexion et création de compte, affichage du mot de passe, accès rapide aux comptes de démonstration |
| Accueil | Recherche, raccourcis, nombre de dossiers actifs et destinations populaires |
| Destinations | Recherche par ville ou pays, filtre par pays et par type de séjour (culture, nature, plage, gastronomie, architecture), offres avec badge d’accessibilité |
| Mes voyages | Onglets À venir, Passés, Annulées, Mon itinéraire et Budget ; frais affichés avant toute annulation |
| Assistant IA | Historique, suggestions de départ, sources, outils appelés, boutons Confirmer et Refuser, photo de la destination citée |
| Notifications | Compteur de non lues, marquage individuel ou global, icône selon le type |
| Profil | Centres d’intérêt, rythme, budget cible et accessibilité |
| Documents | Import PDF, DOCX, TXT ou MD et réindexation (administrateur) |

Pour le conseiller et l’administrateur, le bouton **Réserver** devient **Capacité** : il permet d’ajuster les places d’une offre à une date donnée.

### Structure du code

```text
frontend/src/
├── main.jsx      point d’entrée React
├── App.jsx       connexion, menu, thème et navigation
├── pages.jsx     les pages de l’application
├── api.js        appels HTTP et chargement des données
├── ui.jsx        composants partagés (chargement, erreurs, icônes)
├── photos.jsx    photos des destinations
├── Globe3D.jsx   globe 3D
└── style.css     thèmes et mise en page responsive
```

```mermaid
flowchart TD
    Main["main.jsx"] --> App["App.jsx"]
    App --> Pages["pages.jsx"]
    App --> Globe["Globe3D.jsx"]
    Pages --> Globe
    Pages --> Photos["photos.jsx"]
    Pages --> UI["ui.jsx"]
    App --> Api["api.js"]
    Pages --> Api
    Api -->|"HTTP"| Back["API FastAPI"]
```

### Communication avec l’API

Tous les appels à l’API passent par `api.js`, qui ajoute le jeton JWT, affiche un message clair si le serveur est injoignable et déconnecte l’utilisateur quand la session expire (code 401).

| Écran | Routes utilisées |
|---|---|
| Connexion | `/auth/register`, `/auth/login` |
| Destinations | `/destinations`, `/offers`, `/offers/{id}/availability`, `/reservations` |
| Mes voyages | `/reservations`, `/itineraries`, `/budget`, annulation et frais |
| Assistant IA | `/conversations`, `/assistant/chat`, `/assistant/actions/{id}/{decision}` |
| Notifications | `/notifications`, `/notifications/unread-count`, `/notifications/read-all` |
| Profil | `/me/preferences` |
| Documents | `/documents`, `/documents/reindex` |

L’adresse du backend se configure avec `VITE_API_URL` (par défaut `http://127.0.0.1:8000`).

### Ergonomie

- Mode clair et mode sombre, avec choix mémorisé dans le navigateur.
- Interface adaptée aux écrans moyens et petits.
- Indicateurs de chargement, messages d’erreur et états vides.
- Impression ou export PDF de l’itinéraire.
- Animations désactivées si le système demande de les réduire.
- Photos locales, complétées par des vignettes Wikipédia, avec un visuel de remplacement en cas d’échec.

### Installation et lancement

Prérequis : Node.js 18 ou plus. Lancer d’abord le backend (port 8000), puis dans un second terminal :

```bash
cd frontend
npm install
npm run dev
```

Ouvrir http://localhost:5173.

### Comptes de démonstration (fictifs)

Après `python -m scripts.seed` : `anas@demo.ma` (voyageur), `conseiller@demo.ma`, `admin@demo.ma`, mot de passe `Demo1234!`.

## 📄 Rapport

- [Mini-rapport (PDF)](docs/Rapport_Safarnova_ABID_BOUZERDA.pdf)

## 👩‍💻 Équipe

Marwa ABID et Zeineb BOUZERDA, 3ACINFO, encadrées par Pr. Habib AYAD.

---

## 🧩 2. Backend Scope

The following sections focus on the **Backend**.

It covers the technical implementation, the main project functionalities, the additional features developed beyond the initial requirements and the technologies used.

### Backend Responsibilities

| Area | Responsibilities |
|---|---|
| API | REST endpoints and request handling with FastAPI |
| Authentication | User authentication and access control |
| Database | Data models, persistence and database operations |
| AI | Agent integration and tool orchestration |
| RAG | Travel-document indexing and semantic retrieval |
| MCP | Custom server, client and tool integration |
| Travel services | Destinations, itineraries, budgets and reservations |
| Notifications | User-specific in-app notifications |
| Email | Transactional email delivery |
| Automation | Scheduled travel reminders |
| External services | Destination image retrieval |

---

## 🚀 3. Core Functionalities

The following functionalities implement the main travel-management and AI requirements of the project.

### 🤖 3.1 AI Travel Assistant

The backend provides an AI-powered assistant that processes natural-language travel requests.

**Capabilities:**

- Understand travel-related questions.
- Maintain conversational context.
- Suggest destinations based on user preferences.
- Generate personalized travel recommendations.
- Identify missing information and request clarification.
- Coordinate the appropriate AI tools.

### 🧠 3.2 Retrieval-Augmented Generation (RAG)

The RAG system allows the assistant to retrieve information from a dedicated travel-document corpus before generating an answer.

**Processing workflow:**

```text
Travel Documents
      |
      v
Document Processing
      |
      v
Text Chunking
      |
      v
Embedding Generation
      |
      v
FAISS Vector Index
      |
      v
User Question
      |
      v
Semantic Retrieval
      |
      v
Relevant Context
      |
      v
Language Model
      |
      v
Context-Based Answer
```

**Implemented capabilities:**

- Semantic document retrieval.
- Context-based answer generation.
- Source references when available.
- Handling of questions not covered by the corpus.
- Document indexing and retrieval.

**Technologies:** LangChain, embeddings, FAISS and Gemini.

### 🔌 3.3 MCP — Model Context Protocol

A custom MCP server exposes travel-management operations to the AI agent.

This architecture separates the agent's reasoning from the execution of business operations.

| MCP Tool | Responsibility |
|---|---|
| `rechercher_offres` | Search available travel offers |
| `consulter_voyages` | Retrieve existing travel information |
| `gerer_reservation` | Manage simulated reservations |

The MCP client discovers and invokes the three tools exposed by the custom server. Budget calculation (`calculer_budget_voyage`) is a local LangChain tool.

### 📅 3.4 Itinerary Management

The backend supports travel itinerary operations:

- Generate structured travel itineraries.
- Organize activities by day.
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
- Require confirmation before sensitive actions.

> **Important:** All reservation operations are simulated for academic demonstration purposes. No real payments or commercial bookings are processed.

---

## ⭐ 4. Additional Features Beyond the Initial Requirements

Beyond the core travel-planning and AI functionalities, additional backend features were developed to improve communication, automation and the overall application experience.

These contributions introduce a dedicated notification layer, transactional email delivery, background scheduling and external image integration.

### 🔔 4.1 Complete In-App Notification System

A dedicated notification system was developed to provide each user with personalized notifications stored in the database.

**Implemented features:**

- Notifications associated with individual users.
- Retrieval of notifications belonging to the authenticated user.
- Retrieval of unread notification count.
- Individual notification marking as read.
- Marking all notifications as read.
- User isolation to prevent access to another user's notifications.

**Notification categories:**

| Type | Description |
|---|---|
| `reservation_confirmed` | Reservation confirmation |
| `reservation_modified` | Reservation modification |
| `reservation_cancelled` | Reservation cancellation |
| `travel_reminder` | Upcoming departure reminder |

**Technical contribution:** Database model, notification service, API endpoints, user-specific access control and integration with reservation operations.

### 📧 4.2 Automated Email Notifications with Brevo

An email delivery service was integrated using **Brevo SMTP** to notify users about important travel events.

**Email notifications include:**

- Reservation confirmation.
- Reservation modification.
- Reservation cancellation.
- Upcoming departure reminders.

**Technical implementation:**

- SMTP integration with Brevo.
- Secure configuration through environment variables.
- Port `587` with STARTTLS.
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

This feature automates departure reminders without requiring users to manually check their travel dates.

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

The backend is organized into specialized components with clearly defined responsibilities.

### System Architecture

```mermaid
flowchart TB
    A["🌐 API Request"] --> B["⚡ FastAPI Backend"]

    B --> C["🤖 AI Agent"]
    B --> D[("🗄️ Database")]
    B --> E["🔔 Notification Service"]

    C --> F["🧠 RAG Engine"]
    C --> G["🔌 MCP Client"]

    F --> H[("📚 Travel Corpus / FAISS")]
    G --> I["🛠️ Custom MCP Server"]
    I --> J["Travel Management Tools"]

    E --> K["📧 Brevo SMTP"]

    L["⏰ Background Scheduler"] --> D
    L --> E

    B --> M["🖼️ Image Service"]
    M --> N["Unsplash API"]
```

### Component Responsibilities

| Component | Responsibility |
|---|---|
| FastAPI | HTTP endpoints and application lifecycle |
| AI Agent | Request interpretation and tool orchestration |
| RAG Engine | Semantic retrieval from travel documents |
| FAISS | Vector storage and semantic search |
| MCP Client | Discovery and invocation of MCP tools |
| MCP Server | Exposure of travel-management operations |
| Database | Persistent application data |
| Notification Service | In-app notification management |
| Email Service | Transactional email delivery through Brevo |
| Reminder Scheduler | Automatic detection of upcoming departures |
| Image Service | Destination image retrieval through Unsplash |

---

## 🧰 6. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI | REST API development |
| LangChain | AI agent orchestration |
| Gemini | Language model integration |
| RAG | Document-based knowledge retrieval |
| FAISS | Vector database |
| MCP | AI tool integration protocol |
| SQLAlchemy | Database access |
| SQLite | Local development database |
| Unsplash API | Destination images |
| Brevo SMTP | Email notifications |
| Pytest | Automated testing |

---

## 📁 7. Backend Project Structure

```text
3ACINFO-IA-V5-ABID-MARWA-BOUZERDA-ZEINEB/
│
├── README.md
│
├── docs/            (report and screenshots)
├── frontend/        (React + Vite)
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

| File | Description |
|---|---|
| `app/main.py` | FastAPI initialization and application lifecycle |
| `app/config.py` | Environment variables and configuration |
| `app/db.py` | Database connection and sessions |
| `app/models.py` | Database models |
| `app/security.py` | Authentication and access control |
| `app/routers/` | API endpoints |
| `app/services/agent.py` | AI agent orchestration |
| `app/services/rag.py` | RAG retrieval and generation |
| `app/services/reservations.py` | Reservation business logic |
| `app/services/notifications.py` | In-app notifications and email workflows |
| `app/services/travel_reminders.py` | Automatic departure reminders |
| `app/services/images.py` | Unsplash integration |
| `mcp_server/server.py` | Custom MCP server |
| `tests/` | Automated backend tests |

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

> 🔐 **Security:** Never commit `.env` or publish private API credentials on GitHub.

### Step 6 — Initialize the database

```bash
python -m scripts.create_database   # MySQL only
python -m scripts.seed
```

### Step 7 — Build the RAG index

```bash
python -m scripts.build_index
```

---

## ▶️ 9. Running the Backend

From the `backend` directory, activate the virtual environment and execute:

```bash
uvicorn app.main:app --reload
```

### Available API Resources

| Resource | URL |
|---|---|
| Backend API | [http://127.0.0.1:8000](http://127.0.0.1:8000) |
| Swagger UI | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| ReDoc | [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) |

The custom MCP server is located in `backend/mcp_server/server.py`. Its execution and connection settings should follow the MCP configuration documented in the backend.

---

## 🧪 10. Automated Testing

The backend includes automated tests for its main services and business operations.

Run the test suite from the `backend` directory:

```bash
pytest -v
```

### Main Test Areas

| Test File | Purpose |
|---|---|
| `test_api.py` | API behavior |
| `test_agent_mcp.py` | AI agent and MCP integration |
| `test_images.py` | Destination image retrieval |
| `test_import.py` | Data import operations |
| `test_notifications.py` | Notification behavior and user isolation |
| `test_travel_reminders.py` | Automatic reminder logic |

> **Previous test result:** The previously reported full backend test run completed with **59 passing tests**. Run the suite again after subsequent code changes to confirm the current result.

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

> **Important:** Reservations are simulated for academic demonstration purposes. The application does not process real payments or confirm commercial travel bookings.

---

## 📚 12. Technical Documentation

Additional technical resources are available in the repository:

| File | Description |
|---|---|
| `backend/README.md` | Backend setup and documentation |
| `backend/docs/API.md` | API documentation |
| `backend/docs/TESTS.md` | Testing documentation |
| `backend/docs/openapi.json` | OpenAPI specification |
| `backend/.env.example` | Example environment configuration |

---

## 🎓 13. Backend Contributions

The backend development involved implementing the application's technical foundation, integrating AI services and developing additional functionalities beyond the initial project requirements.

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

### ⭐ Additional Value Delivered

Beyond the core travel-planning requirements, the backend was extended with a communication and automation layer:

| Added Capability | Value Delivered |
|---|---|
| In-app notifications | Users can access personalized notifications |
| Brevo email integration | Important reservation events can trigger email notifications |
| Automatic scheduler | Upcoming departures can trigger reminders |
| Unsplash integration | Destination images can be retrieved through an external API |
| User isolation | Notification data remains restricted to its authenticated owner |
| Duplicate prevention | Processed reminders are tracked in the database |

These additions make the backend more complete by introducing automated communication, scheduled operations and external service integration.

---

<div align="center">

### 🌍 SAFARNOVA — BACKEND

**Intelligent services. Automated operations. Smarter travel. ✈️**

*Mundiapolis University · 3ACINFO · Version V5*

</div>
