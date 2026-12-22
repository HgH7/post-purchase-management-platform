# Software Requirements Specification

**Project:** Post-Purchase Management Platform
**Status:** Finalized specification; formal team approval/sign-off has not been independently verified
**Version:** 1.0

## 1. Purpose

This document describes the implemented and agreed behavior and quality requirements for the Post-Purchase Management Platform. It gives the team a shared reference for implementation and testing. The requirements reconcile the project scope, architecture, database design, source code, API, and automated tests. They describe the implemented MVP rather than merely proposed behavior.

## 2. Scope

The platform helps ecommerce businesses manage work after an order has been placed. Merchant users manage their business's orders, return and exchange requests, refund records, customer support tickets, and reports. Platform Admin users manage merchant accounts and platform access.

The system is planned as a modular monolith: a React frontend communicates with a FastAPI REST API, and the backend uses SQLAlchemy with PostgreSQL. The API returns JSON. Protected API requests use a signed JWT access token.

The platform records and manages post-purchase work. It does not itself process payments or connect to shipping services.

## 3. Actors

| Actor | Description |
|---|---|
| **Platform Admin** | An authenticated platform user who manages merchant accounts and access to the platform. Admin privileges do not automatically grant access to a merchant's operational records. |
| **Merchant** | An authenticated user associated with one merchant account. Merchant users manage that merchant's operational data and cannot access another merchant's data. |

Customers are represented by customer details in orders and support records. The current scope does not define customer accounts or direct customer access to the platform, so customers are not system actors in this SRS.

## 4. Assumptions and constraints

- Each user has one role: `platform_admin` or `merchant`.
- A merchant user is linked to one merchant account. A platform admin has no merchant account link.
- The agreed `users` database design stores a unique email, password hash, role, and optional merchant ID.
- Public user registration is not part of the current requirements. The method for creating the first platform admin and provisioning user credentials must be agreed by the team before deployment.
- Order statuses are `pending`, `processing`, `shipped`, `delivered`, and `cancelled`; return statuses are `requested`, `approved`, `rejected`, and `completed`; refund statuses are `requested`, `approved`, `rejected`, and `recorded`; support-ticket statuses are `open`, `in_progress`, `resolved`, and `closed`. The current API validates these values but does not impose a separate workflow transition matrix.
- The API is implemented under `/api/v1`, as described in `docs/architecture.md`.
- Deactivating a merchant is enforced by authentication checks; an already issued JWT is evaluated against the current merchant/user state for protected operations rather than being server-side revoked.

## 5. Functional requirements

### 5.1 Authentication and Authorization

- **FR-AUTH-01:** The system shall allow an existing user to sign in using their email and password.
- **FR-AUTH-02:** The system shall verify passwords against securely stored password hashes. It shall never store or return plaintext passwords.
- **FR-AUTH-03:** On successful sign-in, the system shall issue a signed JWT access token with an expiry time and the identity and role needed to authorize requests.
- **FR-AUTH-04:** The system shall reject missing, invalid, or expired access tokens on protected endpoints.
- **FR-AUTH-05:** The system shall provide the authenticated user's basic profile and role through an endpoint such as `GET /api/v1/auth/me`.
- **FR-AUTH-06:** The system shall enforce role permissions on the backend. Hiding a page or button in the frontend shall not count as authorization.
- **FR-AUTH-07:** The system shall not provide public registration unless the team explicitly adds that requirement.

### 5.2 Merchant Management

- **FR-MER-01:** A Platform Admin shall be able to create a merchant account.
- **FR-MER-02:** A Platform Admin shall be able to view and update merchant account details and activate or deactivate merchant access.
- **FR-MER-03:** A Platform Admin shall be able to list and view merchant accounts.
- **FR-MER-04:** The system shall deny merchant users access to platform-wide merchant administration operations.
- **FR-MER-05:** Deactivating a merchant or its access shall prevent its users from using protected platform operations. The team shall define whether existing sessions are rejected immediately or when their tokens expire.

### 5.3 Order Management

- **FR-ORD-01:** A Merchant shall be able to create, list, view, and update orders belonging to their merchant account.
- **FR-ORD-02:** Order records shall include the agreed order number, customer details, date, amount, currency, status, and optional tracking number.
- **FR-ORD-03:** The system shall allow a Merchant to update order details and tracking information according to the permitted fields and status rules.
- **FR-ORD-04:** The system shall reject attempts to read or change an order belonging to another merchant.

### 5.4 Returns and Exchanges

- **FR-RET-01:** A Merchant shall be able to record and list return and exchange requests for orders belonging to that merchant.
- **FR-RET-02:** A Merchant shall be able to view a return or exchange request and update its status according to the agreed status rules.
- **FR-RET-03:** Each request shall identify its order, type (`return` or `exchange`), reason, status, and request/update dates.
- **FR-RET-04:** The system shall ensure the linked order and request belong to the authenticated merchant.

### 5.5 Refund Management

- **FR-REF-01:** A Merchant shall be able to list and view refund records belonging to that merchant.
- **FR-REF-02:** A Merchant shall be able to record a refund request and update its review status to an allowed value.
- **FR-REF-03:** A refund shall contain its order, optional return request, amount, currency, status, and request/update dates.
- **FR-REF-04:** The system shall validate that linked orders and return requests belong to the same merchant and that the return request refers to the same order.
- **FR-REF-05:** The system shall only record and manage refund decisions. It shall not send money or call a payment provider.

### 5.6 Customer Support

- **FR-SUP-01:** A Merchant shall be able to create, list, and view support tickets belonging to that merchant.
- **FR-SUP-02:** A Merchant shall be able to update ticket status and assignment according to agreed ticket rules.
- **FR-SUP-03:** A ticket may refer to an order and may be assigned to a user of the same merchant.
- **FR-SUP-04:** The system shall reject links to orders or assigned users belonging to another merchant.

### 5.7 Analytics and Reports

- **FR-REP-01:** A Merchant shall be able to view summary statistics for that merchant's orders, returns, and refunds.
- **FR-REP-02:** A Merchant shall be able to request order, return, and refund report data for that merchant.
- **FR-REP-03:** Report filters such as date ranges and statuses shall be validated by the backend.
- **FR-REP-04:** All report queries shall be restricted to the authenticated merchant. A merchant-supplied merchant ID shall not change the report scope.
- **FR-REP-05:** Platform Admin access to merchant reports is not included unless the team defines and approves a separate permission.

## 6. Role permissions

| Operation | Platform Admin | Merchant |
|---|---|---|
| Sign in and view own authenticated profile | Yes | Yes |
| Create, view, update, activate, or deactivate merchant accounts | Yes | No |
| Use merchant operational endpoints | Not granted by admin role alone | Yes, for own merchant only |
| Manage orders, returns, refunds, and support tickets | No access by default | Yes, for own merchant only |
| View operational reports | No access by default | Yes, for own merchant only |
| Access another merchant's records | No access by default | No |

All decisions shall be enforced by the API. A role that is signed in but lacks permission shall receive a forbidden response.

## 7. Merchant data isolation

- **FR-ISO-01:** The backend shall determine the current user from a verified access token and resolve the merchant ID from that user's stored account, not from a client-controlled value.
- **FR-ISO-02:** Every merchant query that reads or changes an order, return, refund, ticket, or report shall be restricted to the authenticated user's merchant ID.
- **FR-ISO-03:** The backend shall verify that linked records, including orders, return requests, and assigned users, belong to the same merchant before saving a relationship.
- **FR-ISO-04:** Supplying another merchant's ID in a path, query, or request body shall not grant access. The request shall be rejected or treated as a not-found record, consistently with the API's chosen disclosure policy.
- **FR-ISO-05:** The system shall include automated tests proving that a merchant cannot read or modify another merchant's records.

## 8. Input validation and error handling

- **FR-VAL-01:** The API shall validate request body types, required fields, lengths, formats, and allowed enum values before applying a change.
- **FR-VAL-02:** Email addresses shall be validated and treated consistently for login and uniqueness checks.
- **FR-VAL-03:** Amounts shall follow the database rules: order totals cannot be negative and refund amounts must be greater than zero. Currency shall use the agreed three-character format.
- **FR-VAL-04:** Date filters shall use valid dates, and a start date later than the end date shall be rejected.
- **FR-VAL-05:** The API shall validate record ownership and relationships before saving updates.
- **FR-VAL-06:** Invalid input shall return a clear validation response (normally HTTP `422`). Missing or invalid authentication shall return HTTP `401`; authenticated users without permission shall receive HTTP `403`; missing resources shall return HTTP `404`; and uniqueness or state conflicts shall return HTTP `409` where applicable.
- **FR-VAL-07:** Error responses shall explain what the caller can correct without exposing passwords, password hashes, tokens, database credentials, stack traces, or internal implementation details.
- **FR-VAL-08:** Unexpected server errors shall be logged for maintainers and returned to clients as a generic HTTP `500` response.

## 9. Main API interactions

All API requests and responses use JSON except for the standard OAuth2 form submission used by the login endpoint. Protected requests include `Authorization: Bearer <access-token>`. These are proposed resource interactions; detailed field schemas and pagination rules are to be agreed during module implementation.

| API group | Example interactions | Access |
|---|---|---|
| Authentication | `POST /api/v1/auth/login`; `GET /api/v1/auth/me` | Login is public; profile requires a valid token |
| Merchant Management | `GET /api/v1/merchants`; `POST /api/v1/merchants`; `GET /api/v1/merchants/{merchant_id}`; `PATCH /api/v1/merchants/{merchant_id}` | Platform Admin |
| Orders | `GET /api/v1/orders`; `POST /api/v1/orders`; `GET /api/v1/orders/{order_id}`; `PATCH /api/v1/orders/{order_id}` | Merchant, scoped to own merchant |
| Returns & Exchanges | `GET /api/v1/returns`; `POST /api/v1/returns`; `GET /api/v1/returns/{return_id}`; `PATCH /api/v1/returns/{return_id}` | Merchant, scoped to own merchant |
| Refunds | `GET /api/v1/refunds`; `POST /api/v1/refunds`; `GET /api/v1/refunds/{refund_id}`; `PATCH /api/v1/refunds/{refund_id}` | Merchant, scoped to own merchant |
| Customer Support | `GET /api/v1/support/tickets`; `POST /api/v1/support/tickets`; `GET /api/v1/support/tickets/{ticket_id}`; `PATCH /api/v1/support/tickets/{ticket_id}` | Merchant, scoped to own merchant |
| Analytics & Reports | `GET /api/v1/reports/summary`; `GET /api/v1/reports/orders`; `GET /api/v1/reports/returns` | Merchant, scoped to own merchant |

List endpoints should support pagination. Filters shall be documented and validated. The API shall not accept a client-provided merchant ID as proof of access.

## 10. Non-functional requirements

- **NFR-SEC-01:** Passwords shall be stored using a suitable one-way password hashing algorithm and verified without storing plaintext credentials.
- **NFR-SEC-02:** JWTs shall be signed, have a defined expiry, and be verified by the backend on protected requests. Secrets shall come from configuration and shall not be committed to source control.
- **NFR-SEC-03:** Production API traffic and credentials shall be protected with HTTPS.
- **NFR-SEC-04:** Authorization and merchant isolation shall be enforced server-side for every protected operation.
- **NFR-SEC-05:** Logs and error responses shall not disclose passwords, password hashes, bearer tokens, or secrets.
- **NFR-REL-01:** A failure in one request shall return a controlled API error and shall not leave a partially applied database change.
- **NFR-USE-01:** API errors and validation messages shall be understandable enough for the frontend to show a useful correction to the user.
- **NFR-MAINT-01:** The backend shall use the documented modular monolith structure and keep HTTP routes, validation schemas, database models, and business logic understandable and separated by responsibility.
- **NFR-MAINT-02:** The API shall have automated tests for authentication, permissions, validation, and merchant isolation.
- **NFR-COMP-01:** The backend shall expose a versioned JSON REST API under `/api/v1` and shall be usable by the React frontend.
- **NFR-PERF-01:** List and report requests shall support pagination or bounded filters so that a request does not need to return an unbounded set of records. Specific response-time targets require team agreement and are not set in this draft.

## 11. Out of scope

- Real payment processing, payment-provider connections, or sending refunds.
- Shipping-provider integrations or purchasing shipping labels.
- AI features, mobile applications, and subscription billing.
- Public customer accounts, customer self-service portals, and customer-facing login.
- Public user registration.
- Platform Admin access to merchant operational records unless the team approves an explicit requirement.
- Business features not listed in the agreed MVP modules.

## 12. Use case diagram

The UML use case diagram is maintained in [`diagrams/use-case-diagram.puml`](../diagrams/use-case-diagram.puml). It shows the two system actors and the actions in scope. Customers are not actors because this version has no customer-facing interface.

## 14. Implementation reconciliation

The implemented MVP is consistent with this specification in the following areas:

- FastAPI routes, Pydantic request/response schemas, SQLAlchemy models, Alembic migrations, and PostgreSQL are used for the backend modules.
- React/Vite screens communicate with the versioned API for authentication, merchant administration, orders, returns, refunds, support, dashboard, and reports.
- JWT authentication and server-side role/merchant checks are implemented.
- Automated backend and frontend tests cover the available modules and CI executes those checks.
- GitHub Actions is the repository CI entry point.
- Deployment to Vercel/Neon is tracked separately under issue #32 and must be verified before deployment claims are added to the specification.

## 15. Review status and open decisions

This specification is finalized against repository evidence, but there is no verified record of unanimous signatures or formal approval by all four team members. It must not be represented as formally approved without that evidence. Repository owner/team review can supply formal approval, but this document deliberately makes no such claim.

Repository-supported decisions:

1. Public registration is out of scope; initial users and credentials must be provisioned outside the public application.
2. Merchant deactivation is checked by protected API operations; the implementation does not maintain a server-side JWT revocation list.
3. Allowed order, return, refund, and support statuses are the literal values documented above; the API does not currently enforce a complete separate transition-state machine.
4. Ownership failures use the API's implemented not-found/forbidden behavior consistently within each route; clients must not rely on an undocumented global distinction.
5. The project has no verified numeric response-time target; this specification does not invent one.
