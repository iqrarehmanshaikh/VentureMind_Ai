<<<<<<< HEAD
# VentureMind AI

VentureMind AI turns a startup concept into a structured feasibility report with five specialist perspectives: Idea Analyst, Market Researcher, Customer Intelligence, Financial Analyst, and Strategy & Critic.

## Included

- FastAPI with authenticated, per-user startup and analysis records.
- LangGraph workflow with parallel market/customer research, progress updates, persistent checkpoints, and a bounded critic revision pass.
- Centralized Groq → Gemini → OpenRouter generation with Pydantic structured output validation.
- Tavily search when configured; no fabricated research or source citations when search is unavailable.
- Python-calculated financial scenarios, persisted agent outputs, source records, reports, and PDF export.
- Responsive React + TypeScript dashboard, history, report reader, source links, and financial scenarios.
- Alembic migrations and Docker Compose with PostgreSQL 18, FastAPI, and Nginx frontend.

## Environment setup

The repository includes a `.env` file with placeholders. Replace `YOUR_PASSWORD` in `DATABASE_URL`, use a strong `JWT_SECRET`, and add one or more API keys. `.env` is ignored by Git.

```dotenv
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/venturemind_db
GROQ_API_KEY=
GEMINI_API_KEY=
OPENROUTER_API_KEY=
TAVILY_API_KEY=
```

Model defaults are `openai/gpt-oss-120b`, `gemini-3.8-flash`, and `meta-llama/llama-3.3-70b-instruct:free`. Change these with `GROQ_MODEL`, `GEMINI_MODEL`, and `OPENROUTER_MODEL`. Model IDs and free tier availability change; confirm current IDs at [Groq Models](https://console.groq.com/docs/models), [Gemini Models](https://ai.google.dev/gemini-api/docs/models), and [OpenRouter Models](https://openrouter.ai/models). OpenRouter free-model availability is not guaranteed.

## PostgreSQL setup

The local backend connects to `localhost:5432`. Create `venturemind_db` with your PostgreSQL account:

```powershell
psql -U postgres -c "CREATE DATABASE venturemind_db;"
```

Set `DATABASE_URL` to match your server credentials and port. The app supports PostgreSQL via Psycopg 3. If your installed local server is PostgreSQL 18, use its port and credentials. The connection must be configured before migrations can run.

## Run the backend

Use Python 3.11 or newer. In PowerShell from the project root:

```powershell
cd backend
New-Item -ItemType Directory -Path .tmp -Force | Out-Null
$env:TEMP = (Resolve-Path .tmp).Path
$env:TMP = $env:TEMP
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --cache-dir .pip-cache -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Health endpoint: [http://localhost:8000/api/health](http://localhost:8000/api/health). API docs: [http://localhost:8000/docs](http://localhost:8000/docs).

## Run the frontend

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Set `VITE_API_URL` if the backend uses a different address.

## Docker

From the project root, run `docker compose up --build`. This starts PostgreSQL 18, applies migrations, and serves the app at [http://localhost:8080](http://localhost:8080). Set `POSTGRES_PASSWORD` in `.env` first.

To use an existing local database from Docker, set `DATABASE_URL_DOCKER` to a URL using `host.docker.internal`, the local database port, and credentials, then start `docker compose up --build backend frontend` with your local database already running.

## Project structure

- `backend/app/agents/` — five separate analyst modules and shared prompts.
- `backend/app/core/llm_factory.py` — provider order, timeouts, JSON generation, and safe logging.
- `backend/app/agent_schemas.py` — Pydantic agent output schemas.
- `backend/app/workflow.py` — shared LangGraph state, parallel nodes, revision routing, and SQLite checkpointing.
- `backend/app/tools/` — Tavily research and deterministic finance calculations.
- `backend/app/database/models.py` — users, startups, analyses, agent outputs, sources, financial models, reports, and feedback.
- `backend/alembic/` — database migrations.
- `frontend/src/` — React dashboard and styles.

## Limitations

- Configure at least one LLM key for generated findings. Fallback output is explicitly labeled when credentials are missing or providers are unavailable.
- Configure `TAVILY_API_KEY` for live market research; without it, the report notes the evidence gap.
- Pricing and cost assumptions are illustrative until validated with customers and suppliers.
- Long analyses run in the API process. Multi-instance production use needs a shared job queue and checkpoint store.
- Tests use mocks and require the backend dependencies; run them from `backend` with `python -m pytest`.
=======
# VentureMind_Ai
>>>>>>> 360a9c2d73b98af9669f82427ddea34d608f4a69
