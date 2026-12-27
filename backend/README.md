# Backend MarZeitrip (Windows 11)

## Fonctionnalités
Comptes et rôles, préférences, destinations du monde, offres, itinéraires sourcés, budget, réservations simulées
avec frais d'annulation, notifications en application et par e-mail, galerie d'images Unsplash, RAG avec sources,
agent LangChain multilingue, serveur MCP (3 outils), journal de l'agent.

## Architecture
```
Frontend ── API FastAPI ── règles métier ── MySQL
                 │                            ▲
              Agent LangChain (Gemini)        │
                 ├── RAG (FAISS) ── data/corpus, storage/uploads
                 ├── calculer_budget_voyage
                 └── client MCP ══ stdio ══ serveur MCP (mcp_server/server.py)
```
Choix : l'identité vient du jeton de session (jamais du modèle) ; toute écriture proposée par l'agent reste en
attente jusqu'au « oui » ; FAISS et les embeddings Gemini évitent d'installer de gros modèles.

## Prérequis
- Python 3.12 ou 3.13 (64 bits), cocher « Add to PATH »
- MySQL Server 8 (dans l'installateur, choisir « Server only » pour économiser le disque)
- Git
- Une clé gratuite Gemini : https://aistudio.google.com/apikey
- Environ 400 Mo pour les bibliothèques, en plus de MySQL

## Installation (PowerShell, dans le dossier backend)
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --no-cache-dir -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"   # valeur pour JWT_SECRET
notepad .env          # mot de passe MySQL, JWT_SECRET, GOOGLE_API_KEY
.venv\Scripts\python -m scripts.create_database
.venv\Scripts\python -m scripts.seed
.venv\Scripts\python -m scripts.build_index
```
Mot de passe dans `DATABASE_URL` : lettres, chiffres et `_` uniquement.
**Pas assez de place pour MySQL ?** Pour développer, mettez `DATABASE_URL=sqlite:///marzeitrip.db`
et sautez `create_database`. Revenez à MySQL avant le rendu si c'est votre choix annoncé.

## Lancement
```powershell
.venv\Scripts\python -m uvicorn app.main:app
```
Puis ouvrir http://127.0.0.1:8000/docs. N'utilisez pas `--reload` : sous Windows il peut empêcher le lancement du
serveur MCP. Le serveur MCP (stdio) est démarré automatiquement par le backend ; rien d'autre à lancer.

## Comptes fictifs (mot de passe `Demo1234!`)
admin@demo.ma, conseiller@demo.ma, anas@demo.ma, hind@demo.ma, bennani@demo.ma, salma@demo.ma ...

## Données réelles
- Villes : OpenFlights (https://openflights.org/data, licence ODbL).
- Lieux et guides d'une ville, à la demande :
  `.venv\Scripts\python -m scripts.import_real_data "Tokyo" --country Japan`
  (OpenStreetMap, ODbL ; Wikivoyage, CC BY-SA 4.0 ; citez ces sources).
- Les **prix, disponibilités, comptes et réservations sont fictifs**. Aucune plateforme de réservation commerciale
  n'est appelée.
- Les guides de `data/corpus` ont été rédigés pour le projet : à relire et vérifier.

## Variables d'environnement
Voir `.env.example`. Ne publiez jamais `.env`.
- Notifications e-mail : renseignez `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` et
  `SMTP_FROM_EMAIL` avec votre fournisseur SMTP. Les notifications dans l'application restent actives sans SMTP.
- Images de destinations : renseignez `UNSPLASH_ACCESS_KEY` avec l'Access Key Unsplash. Sans clé, l'endpoint d'images répond
  `503 images_non_configurees`.
- Les images sont hotlinkées depuis les URL Unsplash originales et incluent l'attribution avec les liens requis.
  Le frontend doit appeler `POST /destinations/images/{photo_id}/use` seulement si l'utilisateur choisit ou
  applique effectivement une photo ; une simple recherche/affichage ne déclenche pas d'événement de téléchargement.
- Les migrations de notification ajoutent uniquement la colonne `notifications.type` lors du démarrage et
  conservent les notifications existantes.

## Tests
Voir [docs/TESTS.md](docs/TESTS.md). Contrat pour le frontend : [docs/API.md](docs/API.md).
