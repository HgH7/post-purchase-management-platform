# Post-Purchase Management Platform

A platform for ecommerce businesses to manage post-purchase operations. The current starter includes a React + Vite frontend and a FastAPI health endpoint.

## Requirements

- Python 3.12 or newer
- Node.js 20.19+ (or 22.12+) and npm

## Run the backend

From the repository root, create and activate a virtual environment and install the backend packages:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Start the API from the `backend` directory:

```bash
uvicorn app.main:app --reload --env-file .env
```

The API documentation is at `http://localhost:8000/docs`. The health check is at `http://localhost:8000/health` and returns `{"status":"ok"}`. It confirms that the API is running; it does not check a database connection.

## Run the frontend

In a separate terminal, from the repository root:

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
npm run dev
```

Open the local address printed by Vite. The page calls the backend health check using `VITE_API_BASE_URL` from `frontend/.env`.

## Run backend tests

With the backend virtual environment active:

```bash
cd backend
python -m pytest tests
```

## Run the backend database

Start the local PostgreSQL database from the repository root:

```bash
docker compose up -d db
```

The example `backend/.env` points to this database. From `backend/`, apply the schema migration:

```bash
python -m alembic upgrade head
```

New schema changes should use reviewed Alembic migrations. GitHub Actions runs the migrations and database tests against PostgreSQL 16.
