# System Architecture and API Structure

## 1. Introduction

The Post-Purchase Management Platform helps ecommerce businesses manage work that happens after an order is placed. Merchants use it to manage orders, returns and exchanges, refunds, customer support, and reports. Platform admins manage merchants and access to the platform.

The application uses a modular monolith: one React frontend communicates with one FastAPI backend, which stores data in PostgreSQL. The backend is organized by responsibility and business module, while remaining one application to build and run.

## 2. System Architecture

The browser loads the React application. The frontend sends HTTPS requests to the FastAPI REST API, including a JWT access token for protected operations. FastAPI checks the token and permissions, runs the relevant application logic, and reads or updates PostgreSQL through SQLAlchemy. The API returns JSON for the frontend to display.

```mermaid
flowchart LR
    User[Platform Admin or Merchant] --> Browser[Browser]
    Browser --> React[React + Vite frontend]
    React -->|HTTPS REST requests, JSON, JWT| API[FastAPI backend]
    API --> Auth[Authentication and role checks]
    Auth --> Routes[Module routes and services]
    Routes --> ORM[SQLAlchemy]
    ORM --> DB[(PostgreSQL)]
    DB --> ORM
    ORM --> Routes
    Routes -->|JSON response| React
```

## 3. Technology Stack

- **React** builds the interactive pages and reusable interface components.
- **Vite** runs the frontend during development and bundles it for deployment.
- **Python** is the backend programming language.
- **FastAPI** defines HTTP endpoints, validates input, and returns API responses.
- **PostgreSQL** stores platform, merchant, and operational data.
- **SQLAlchemy** maps Python models to database tables and runs database queries.
- **JWT** carries the authenticated user's identity and role between the frontend and backend. The backend verifies each token before allowing protected actions.

## 4. Frontend Structure

The frontend groups pages by the work users need to do. Shared components such as navigation, forms, tables, and status labels can be reused across modules. API services keep HTTP calls out of page components and provide a single place to attach the access token and handle responses.

- **Pages:** login, orders, returns and exchanges, refunds, support tickets, reports, and merchant administration.
- **Components:** shared navigation, data tables, forms, loading and error messages, and status labels.
- **API services:** authentication and separate client modules for each business area. They call the backend's `/api/v1` endpoints.
- **Route access:** the frontend can hide pages that a role cannot use, but the backend remains responsible for enforcing permissions.

## 5. Backend Structure

FastAPI routes define the HTTP interface and pass work to services. Schemas validate request data and shape responses. SQLAlchemy models describe stored records. Services hold business rules and coordinate database operations. A shared database module creates the SQLAlchemy engine and session configuration.

Routes should stay focused on HTTP concerns; database queries and merchant ownership checks should be applied consistently in the service or data-access layer. Authentication dependencies provide the current user and role to protected routes.

## 6. API Structure

The API uses the `/api/v1` prefix and JSON request and response bodies. Protected endpoints require `Authorization: Bearer <access-token>`. The examples below show the intended resource groups; they are a starting contract for implementation and team agreement.

| Group | Example endpoints | Purpose |
|---|---|---|
| Authentication | `POST /api/v1/auth/login`, `GET /api/v1/auth/me` | Sign in and return the current user's profile and role. |
| Orders | `GET /api/v1/orders`, `GET /api/v1/orders/{order_id}`, `PATCH /api/v1/orders/{order_id}` | List, view, and update order details or tracking status. |
| Returns & Exchanges | `GET /api/v1/returns`, `POST /api/v1/returns`, `GET /api/v1/returns/{return_id}`, `PATCH /api/v1/returns/{return_id}` | Submit and manage return or exchange requests and their status. |
| Refunds | `GET /api/v1/refunds`, `GET /api/v1/refunds/{refund_id}`, `PATCH /api/v1/refunds/{refund_id}` | Review refund requests and update their status. This records refund management; it does not process payments. |
| Customer Support | `GET /api/v1/support/tickets`, `POST /api/v1/support/tickets`, `GET /api/v1/support/tickets/{ticket_id}`, `PATCH /api/v1/support/tickets/{ticket_id}` | Create, assign, and manage support tickets. |
| Analytics & Reports | `GET /api/v1/reports/summary`, `GET /api/v1/reports/orders`, `GET /api/v1/reports/returns` | Show order, return, and refund statistics for the merchant. |
| Merchant Management | `GET /api/v1/merchants`, `POST /api/v1/merchants`, `GET /api/v1/merchants/{merchant_id}`, `PATCH /api/v1/merchants/{merchant_id}` | Let platform admins register merchants and manage platform access. |

List endpoints should support pagination. Any filters, such as a date range or status, should be validated by the backend. Only platform admins can use merchant administration endpoints; merchants can only query their own operational records and reports.

## 7. Authentication and Roles

After a successful login, the backend issues a signed JWT access token. The frontend sends it with each protected request. FastAPI verifies the signature and expiry, then loads or identifies the user and applies the relevant role checks. Invalid or missing credentials receive `401 Unauthorized`; a signed-in user without the required role receives `403 Forbidden`.

- **Platform Admin:** can manage merchant accounts and platform access. Admin access does not automatically grant access to a merchant's operational records; any such capability would need an explicit project decision and permission rule.
- **Merchant:** can manage their own orders, returns, refunds, support tickets, and reports. A merchant cannot manage other merchants or read another merchant's data.

## 8. Merchant Data Isolation

The backend derives the authenticated user from the verified token and resolves that user to their merchant account. For merchant requests, queries are always restricted by that trusted merchant identity, for example by filtering orders with the authenticated merchant's ID. The backend applies the same ownership check before reading, changing, or deleting a record.

The backend must not trust a `merchant_id` supplied in a URL, query string, or request body to determine ownership. It either ignores that value for merchant operations or rejects a mismatch. Platform admins use separate role-protected merchant management operations. This keeps the isolation rule enforced even if a user changes a request in the browser.

## 9. Request Flow

For example, when a merchant opens an order:

1. React calls `GET /api/v1/orders/{order_id}` and sends the JWT in the authorization header.
2. FastAPI verifies the token and identifies the user and role.
3. The route calls the order service with the authenticated user's context.
4. The service checks that the user is a merchant and queries SQLAlchemy for the order using both its ID and the user's merchant ID.
5. SQLAlchemy runs the query against PostgreSQL and maps the result to a model.
6. The service returns the order; FastAPI validates and serializes it through a response schema as JSON.
7. React receives the response and displays the order, or shows an appropriate error if authentication, permissions, or lookup fails.

## 10. Project Structure

This is a proposed structure to guide implementation; folders can be added as the corresponding code is developed.

```text
post-purchase-management-platform/
├── frontend/
│   ├── src/
│   │   ├── api/                 # API client and module request functions
│   │   ├── components/          # Shared interface components
│   │   ├── pages/               # Login and module pages
│   │   ├── hooks/                # Shared React hooks
│   │   ├── App.jsx
│   │   └── main.jsx
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/                 # FastAPI router assembly and dependencies
│   │   ├── core/                # Settings, security, and shared configuration
│   │   ├── db/                  # Engine, session, and database setup
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Request and response schemas
│   │   ├── services/            # Business rules and database operations
│   │   └── main.py              # FastAPI application entry point
│   └── requirements.txt
├── docs/
│   ├── project-scope.md
│   └── architecture.md
└── README.md
```

The backend can group routers, schemas, models, and services by module as the codebase grows. This keeps the application modular without introducing separate services or deployments.
