# AI Data Analytics Agent

## 1. Project Overview
An autonomous, conversational AI Data Scientist that accepts CSV uploads and answers analytical questions. Built with a robust Python/FastAPI backend, SQLAlchemy/PostgreSQL for persistent state, and a modern Next.js frontend.

## 2. Architecture
```text
Browser (Next.js)
  │
  ▼
Next.js Server Proxy (Injects X-API-Key)
  │
  ▼
FastAPI (REST API)
  │
  ├── DatasetStore / ConversationStore / RunStore
  │       (SQLAlchemy -> PostgreSQL)
  │
  ▼
Background Agent Runner (Async execution)
  │
  ▼
DataScientistAgent (LLM via Groq)
  │
  ├── Analytics Tools (Pandas)
  ├── ML Tools (scikit-learn)
  └── Query Tools (DuckDB)
```

## 3. Features
- **Dataset Upload & Preview:** Supports large CSV ingestion up to 50MB with immediate grid preview.
- **Conversational Memory:** Context-aware multi-turn analytical sessions.
- **Async Execution:** Heavy AI analyses run non-blocking in the background, utilizing long-polling.
- **Cost-Aware Execution:** Built-in deterministic tool result caching.
- **Security & Reliability:** Idempotency keys, rate-limiting, standardized JSON errors without tracebacks, API Key protection.

## 4. Local Development

**Backend:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs

## 5. Environment Variables
Copy `.env.example` to `.env` to configure the system.
Key variables:
- `ENVIRONMENT`: `development`, `testing`, or `production`
- `DATABASE_URL`: Connection string (PostgreSQL for prod, SQLite for dev)
- `API_KEY`: Secures the backend API.
- `NEXT_PUBLIC_API_BASE_URL`: (Frontend only) Target backend URI.

## 6. Database Setup
The application uses SQLite by default in development (`sqlite:///./data/app.db`) and PostgreSQL in Docker production. Ensure the `data/uploads` directory exists and is writable.

## 7. Alembic Migrations
Database schemas are version-controlled with Alembic.
To apply migrations:
```bash
alembic upgrade head
```
To generate a new migration after modifying `app/db/models.py`:
```bash
alembic revision --autogenerate -m "Description"
```

## 8. Docker Deployment
Easily spin up the complete application stack (Next.js, FastAPI, PostgreSQL) using Docker Compose:
```bash
docker compose up --build -d
```
*Note: The frontend operates at port 3000, backend at 8000.*

## 9. API Documentation
Once the backend is running, full OpenAPI documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

Key endpoints include:
- `GET /health` & `GET /ready` (Health checks)
- `POST /api/v1/datasets` (File upload)
- `POST /api/v1/chat` (Submit analytical question, returns async `run_id`)
- `GET /api/v1/runs/{run_id}` (Poll run status)
- `GET /api/v1/conversations/{conversation_id}` (Retrieve history)

## 10. Testing
**Backend Tests (pytest):**
```bash
source .venv/bin/activate
PYTHONPATH=. pytest tests/ -q
```
**Frontend Tests (lint/build):**
```bash
cd frontend
npm run lint
npm run build
```

## 11. Production Deployment
In production (`ENVIRONMENT=production`), the application strictly enforces:
- An explicit non-default `API_KEY`
- An explicit non-SQLite `DATABASE_URL` (e.g., PostgreSQL)
- An explicit `CORS_ORIGINS` (no wildcards)
- `DEBUG=False`

*Note: The current rate limiter is process-local and therefore insufficient for horizontally scaled multi-worker deployments. A reverse proxy/load balancer should handle HTTPS termination.*

## 12. Backup/Recovery
PostgreSQL holds the authoritative metadata, while `data/uploads/` holds physical CSV dataset files. **Both must be backed up consistently.**

**Database Backup:**
```bash
docker compose exec postgres pg_dump -U user app_db > backup.sql
```
**Database Restore:**
```bash
cat backup.sql | docker compose exec -T postgres psql -U user -d app_db
```
**Files Backup:** Simply archive the mounted volume directory (`./data/uploads`).

## 13. Known Limitations
- **Docker E2E Validation:** If developed in a strict daemonless sandbox environment, full Docker composition and real-browser End-to-End validation must be performed physically on a machine with Docker daemon access.
- **Process-Local Rate Limiting:** Rate limiting state is currently isolated in-memory per FastAPI worker process.
- **Horizontal Scaling:** Because `data/uploads` relies on local disk mounts, horizontally scaling the backend container requires a shared volume mount (e.g., EFS/NFS) or an S3 backend integration.
