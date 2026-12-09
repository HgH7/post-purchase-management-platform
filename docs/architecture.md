# System architecture and API structure

## System overview

The Post-Purchase Management Platform helps ecommerce merchants manage orders, returns, exchanges, refunds, customer support, and reporting. Merchants work with their own business data. Platform Admins manage merchants and platform access.

A React frontend sends JSON requests over HTTPS to one FastAPI application backed by one PostgreSQL database. The backend is a modular monolith. Each business module owns its routes and business rules, and all six modules run in the same application. Modules can call each other's services in Python when they need a shared operation, such as checking that a return belongs to an order.

Refunds are recorded and tracked in the platform. Real payment processing, shipping integrations, AI features, mobile applications, and subscription billing are outside the project scope.

## Technology stack

| Technology | Responsibility |
| --- | --- |
| React | Renders pages and reusable UI components for merchants and Platform Admins. |
| Vite | Runs the frontend development server and builds the React application. |
| Python and FastAPI | Implement the HTTP API, validate requests and responses, and run business rules. |
| SQLAlchemy | Maps Python models to database tables and manages queries and transactions. |
| PostgreSQL | Stores platform accounts, merchants, and business records and enforces database constraints. |
| JWT | Carries the signed identity of the authenticated user in requests to protected routes. |

## System architecture diagram

The API routers use shared authentication and authorization dependencies. After a protected request passes those checks, its router calls the corresponding module service.

```mermaid
flowchart TD
    UI["React frontend built with Vite"]
    UI -->|"HTTPS and JSON, bearer token on protected requests"| API
    subgraph Backend["FastAPI application"]
        API["API routers and schemas"]
        API <-->|"Issue JWT at login, verify identity and check access on protected requests"| Auth["Authentication and authorization"]
        API --> Orders["Order Management"]
        API --> Returns["Returns & Exchanges"]
        API --> Refunds["Refund Management"]
        API --> Support["Customer Support"]
        API --> Analytics["Analytics & Reports"]
        API --> Merchants["Merchant Management"]
        Auth --> Data["SQLAlchemy models and sessions"]
        Orders --> Data
        Returns --> Data
        Refunds --> Data
        Support --> Data
        Analytics --> Data
        Merchants --> Data
    end
    Data --> DB[("PostgreSQL")]
```

## Frontend structure

- **Pages** map to application screens. They load the data a screen needs and manage loading, error, and empty states.
- **Components** render reusable UI such as order tables, status labels, forms, and navigation.
- **API services** wrap requests by module. A shared HTTP client adds the API base URL and bearer token, parses JSON responses, and handles common errors. A `401` prompts the user to sign in again. A `403` displays an access error.

The frontend can hide controls based on the user's role. The API independently authorizes every protected request.

## Backend structure

| Layer | Responsibility |
| --- | --- |
| Routes | Define URLs and HTTP methods, declare authentication and role dependencies, and call services. |
| Schemas | Validate request bodies and define the fields returned to the frontend. |
| Services | Apply business rules, enforce merchant scope in queries, and coordinate related operations. |
| Models | Define SQLAlchemy mappings for tables, relationships, and constraints. |
| Database | Configure the engine and provide a session for each request. Related writes use one transaction and roll back together if an operation fails. |

## API structure

All paths below are relative to `/api/v1`. These are representative endpoints for team review. The routers use JSON for request and response bodies and expose their schemas through FastAPI's OpenAPI documentation.

| Module | Example endpoints | Access |
| --- | --- | --- |
| Order Management | `GET /orders`, `GET /orders/{order_id}`, `PATCH /orders/{order_id}` | Merchant, scoped to their business |
| Returns & Exchanges | `GET /returns`, `POST /returns`, `PATCH /returns/{return_id}` | Merchant, scoped to their business. The request type distinguishes a return from an exchange. |
| Refund Management | `GET /refunds`, `POST /refunds`, `PATCH /refunds/{refund_id}` | Merchant, scoped to their business. Endpoints record refunds and update their status. |
| Customer Support | `GET /support/tickets`, `POST /support/tickets`, `PATCH /support/tickets/{ticket_id}` | Merchant, scoped to their business |
| Analytics & Reports | `GET /analytics/summary`, `GET /reports/orders` | Merchant, scoped to their business |
| Merchant Management | `GET /merchants`, `POST /merchants`, `PATCH /merchants/{merchant_id}` | Platform Admin, for merchant records and platform access |

`POST /auth/login` is shared by both roles and sits outside the six business modules. Resource IDs appear in paths, and list filters use query parameters. Typical responses include `200` for successful reads or updates, `201` for creation, and `422` for schema validation errors.

## Authentication and authorization

At login, FastAPI verifies the submitted credentials against the stored password hash and issues a signed, expiring JWT with the user ID as its subject. React sends the token in the `Authorization: Bearer <token>` header for protected requests. A shared FastAPI dependency validates the signature and expiry, then loads the current account to check its active status, role, and merchant association.

A **Merchant** can use the five business modules within their own merchant scope. A **Platform Admin** can manage merchant records and platform access through explicitly authorized admin routes. Any future platform-level operation requires an explicit role check on its route. Missing, expired, or invalid credentials return `401`. A signed-in user whose role lacks permission for a route receives `403`.

## Merchant data isolation

Merchant-owned tables carry a required `merchant_id` linked to the merchant record. The backend takes the effective merchant ID from the authenticated account and assigns it when creating records. Client input cannot set or change that ownership.

Every merchant query includes the effective merchant ID, including list queries, lookups, writes, and report aggregates. A lookup by record ID also filters by merchant ID and returns `404` when no record matches in that scope. For a write linking related records, such as creating a refund for an order, the service resolves the referenced order within the same merchant scope before saving. Platform Admin routes have separate role checks and use only the platform-level access their operation requires.

When implementing these rules, test with two merchants. Verify that each can access their own records and receives a `404` for direct access to the other's records, that cross-merchant references are rejected, and that lists and reports contain only the caller's data.

## Data flow

1. A merchant opens an order page. The React API service sends `GET /api/v1/orders/{order_id}` with the bearer token.
2. FastAPI validates the token, loads the current account, and checks the Merchant role. The route passes the order ID and the account's merchant ID to the order service.
3. The service uses SQLAlchemy to query PostgreSQL for an order matching both IDs.
4. FastAPI serializes a matching record through the response schema and returns JSON. If the scoped lookup finds no order, it returns `404`.
5. React renders the order or displays the corresponding error.

## Proposed project structure

Keep the root README and project documentation alongside two application directories. Add files when their modules are implemented.

```text
post-purchase-management-platform/
├── README.md
├── docs/
│   └── architecture.md
├── frontend/
│   └── src/
│       ├── pages/
│       ├── components/
│       └── api/
└── backend/
    ├── app/
    │   ├── main.py
    │   ├── auth.py
    │   ├── db.py
    │   ├── routes/
    │   ├── schemas/
    │   ├── services/
    │   └── models/
    └── tests/
```

Use matching module names across backend folders, for example `orders.py` in routes, schemas, services, and models. `main.py` registers routers, `auth.py` contains the shared authentication and role checks, and `db.py` owns database setup and sessions.
