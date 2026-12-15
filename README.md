# Post-Purchase Management Platform

A platform for ecommerce businesses to manage post-purchase operations. The application includes a React + Vite merchant order screen and a FastAPI backend. Merchants can create, browse, filter, and update their own orders.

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

Before signing in, set `JWT_SECRET_KEY` in `backend/.env` to a private random value of at least 32 characters. You can generate one with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

The API documentation is at `http://localhost:8000/docs`. The health check is at `http://localhost:8000/health` and returns `{"status":"ok"}`. It confirms that the API is running; it does not check a database connection.

## Authentication API

- `POST /api/v1/auth/login` accepts form fields named `username` (enter the user's email) and `password`. It returns a bearer access token.
- `GET /api/v1/auth/me` returns the signed-in user's ID, email, role, and merchant ID when applicable. Send the token in `Authorization: Bearer <access-token>`.

The backend reads users from the shared SQLAlchemy `User` model. There is no public registration endpoint. Passwords are hashed with Argon2, and access tokens expire after 30 minutes. Role and merchant ownership checks belong on protected backend routes; the frontend cannot grant access by submitting a merchant ID.

## Run the frontend

In a separate terminal, from the repository root:

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
npm run dev
```

Open the local address printed by Vite. The page signs in through the existing authentication API and calls the order endpoints using `VITE_API_BASE_URL` from `frontend/.env`. Use an existing merchant account; this project does not provide public registration.

## Run backend tests

With the backend virtual environment active:

```bash
cd backend
python -m pytest tests
```

Authentication tests use the test database fixture and a test-only JWT key. They do not require a real JWT secret.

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

## Order management

The merchant order API is under `/api/v1/orders`:

- `GET /api/v1/orders` lists the signed-in merchant's orders. It accepts `page`, `page_size`, `status`, `date_from`, and `date_to` query parameters.
- `POST /api/v1/orders` creates an order for the signed-in merchant.
- `GET /api/v1/orders/{order_id}` views one of that merchant's orders.
- `PATCH /api/v1/orders/{order_id}` updates permitted order fields, including status and a manually entered tracking number.

The current order statuses are `pending`, `processing`, `shipped`, `delivered`, and `cancelled`. Tracking is stored as entered; the application does not contact shipping providers or process payments.

## Run frontend tests

From the repository root:

```bash
npm test --prefix frontend
npm run build --prefix frontend
```

GitHub Actions runs these frontend tests and builds the production bundle.
