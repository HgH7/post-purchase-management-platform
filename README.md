# Post-Purchase Management Platform

The Post-Purchase Management Platform helps ecommerce businesses manage work after an order is placed. Merchants manage their own orders, returns and exchanges, refund records, support tickets, and reports. Platform admins manage merchant accounts and platform access.

## Main features

- Authentication and role-based access
- Merchant account management
- Order management and manual tracking details
- Returns, exchanges, and refund records
- Customer support tickets
- Merchant dashboard and reports

Each merchant can access only their own operational data. The platform records refund decisions but does not process payments, and it does not connect to shipping providers.

## Technologies

- React and Vite for the frontend
- Python and FastAPI for the backend API
- PostgreSQL and SQLAlchemy for data storage
- JWT access tokens for protected API requests

## Project documents

- [Project scope](docs/project-scope.md)
- [Software Requirements Specification](docs/SRS.md)
- [System architecture](docs/architecture.md)
- [Database design](docs/database-design.md)
- [Entity relationship diagram](diagrams/er-diagram.md)
- [Use case diagram](diagrams/use-case-diagram.puml)
- [Class diagram](diagrams/class-diagram.puml)
- [Order request sequence diagram](diagrams/order-request-sequence.puml)
- [Milestones](docs/milestones.md)
- [Development workflow](docs/development-workflow.md)
- [Scrum meeting notes template](docs/scrum/meeting-notes-template.md)

## Temporary demo

This temporary Vercel and Neon demo was deployed manually from `108adc9`. Team approval and CI-gated deployment are pending under [issue #32](https://github.com/HgH7/post-purchase-management-platform/issues/32).

- [Public web app](https://post-purchase-demo-web.vercel.app)
- [Public API health check](https://post-purchase-demo-api.vercel.app/health)

See the [deployment guide](docs/deployment.md) for verification results, the CI activation plan, and demo account provisioning.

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

## Returns and exchanges

Merchants can open **Returns & exchanges** from the Orders screen. Select an order, choose return or exchange, and enter a reason. Open an existing request to read its details and change its status.

- `GET /api/v1/returns` lists the signed-in merchant's requests. It accepts `page`, `page_size`, `status`, and `order_id`.
- `POST /api/v1/returns` creates a request with `order_id`, `request_type` (`return` or `exchange`), and `reason`. The order must belong to the signed-in merchant.
- `GET /api/v1/returns/{return_id}` returns one of the merchant's requests.
- `PATCH /api/v1/returns/{return_id}` updates only `status`.

New requests start as `requested`. The supported statuses are `requested`, `approved`, `rejected`, and `completed`. This feature uses the `returns` table from the initial database migration.

## Refund management

Merchants can open **Refunds** from the Orders or Returns screen. Select an order, optionally link one of its return requests, and record a refund amount. Open a refund record to change its status.

- `GET /api/v1/refunds` lists the signed-in merchant's refunds. It accepts `page`, `page_size`, `status`, and `order_id`.
- `GET /api/v1/refunds/{refund_id}` returns a refund only when it belongs to the signed-in merchant.
- `PATCH /api/v1/refunds/{refund_id}` updates only the status.

Refund creation records a decision and does not send money or call a payment provider. The order and optional return request must belong to the signed-in merchant, and a linked return request must refer to the same order. The amount must be positive with at most two decimal places. The three-letter currency code must match the order currency. Supported statuses are `requested`, `approved`, `rejected`, and `recorded`.

## Customer support

Merchants can open **Support** from the Orders screen. Tickets store the customer's name and email, a subject, and a description. An order and a merchant user can be linked during creation or from the ticket details.

- `GET /api/v1/support/tickets` lists the signed-in merchant's tickets. It accepts `page`, `page_size`, and `status`.
- `POST /api/v1/support/tickets` creates a ticket with `customer_name`, `customer_email`, `subject`, `description`, and optional `order_id` and `assigned_to_user_id`.
- `GET /api/v1/support/tickets/{ticket_id}` returns ticket details.
- `PATCH /api/v1/support/tickets/{ticket_id}` accepts `status`, `order_id`, and `assigned_to_user_id`. Send `null` to clear an order or assignee.
- `GET /api/v1/support/assignees` lists eligible merchant users by ID and email. It accepts `page` and `page_size`.

New tickets start as `open`. The supported statuses are `open`, `in_progress`, `resolved`, and `closed`. The API verifies that any order or assignee belongs to the signed-in merchant. Tickets use the `support_tickets` table from the initial database migration.

## Merchant dashboard and reports

Merchant users land on a dashboard with live counts for orders, requested returns, refund records, and open support tickets. The Reports screen provides order counts and sales totals by currency, returns grouped by status and reason, and refund counts and amounts by currency/status.

- `GET /api/v1/reports/summary` returns the four dashboard counts.
- `GET /api/v1/reports/orders` returns order counts, sales by currency, and counts by status.
- `GET /api/v1/reports/returns` returns counts by status and reason.
- `GET /api/v1/reports/refunds` returns refund counts and amounts by currency and status.

All report endpoints require an authenticated merchant and accept optional inclusive `date_from` and `date_to` calendar dates. Orders use `order_date`; returns and refunds use their request timestamps; support tickets use `created_at`. The backend scopes every query to the authenticated merchant. Amounts remain separated by currency so totals in different currencies are never added together.

## Run frontend tests

From the repository root:

```bash
npm test --prefix frontend
npm run build --prefix frontend
```

GitHub Actions runs these frontend tests and builds the production bundle.
