# Database Design

This is a simple PostgreSQL design for the MVP. Each table has a UUID primary key. Dates use `TIMESTAMPTZ`; money uses `NUMERIC(12,2)` with a `CHAR(3)` currency code. `created_at` and `updated_at` are set by the backend.

## Merchants

Stores the ecommerce businesses using the platform.

| Column | Type | Key / rule |
|---|---|---|
| `id` | `UUID` | Primary key |
| `name` | `VARCHAR(150)` | Required |
| `is_active` | `BOOLEAN` | Required, defaults to `TRUE` |
| `created_at` | `TIMESTAMPTZ` | Required |
| `updated_at` | `TIMESTAMPTZ` | Required |

One merchant can have many users and operational records. Platform admins manage merchant accounts.

## Users

Stores login identities and roles.

| Column | Type | Key / rule |
|---|---|---|
| `id` | `UUID` | Primary key |
| `merchant_id` | `UUID` | Optional foreign key to `merchants.id`; set for merchant users |
| `email` | `VARCHAR(254)` | Required, unique |
| `password_hash` | `TEXT` | Required |
| `role` | `VARCHAR(20)` | Required; `platform_admin` or `merchant` |
| `created_at` | `TIMESTAMPTZ` | Required |
| `updated_at` | `TIMESTAMPTZ` | Required |

A check constraint keeps the role and merchant link consistent: merchant users need a `merchant_id`, while platform admins have none. Each merchant can have many users. A user can be assigned to many support tickets.

## Orders

Stores the order information needed to manage post-purchase work and produce reports.

| Column | Type | Key / rule |
|---|---|---|
| `id` | `UUID` | Primary key |
| `merchant_id` | `UUID` | Required foreign key to `merchants.id` |
| `external_order_number` | `VARCHAR(100)` | Required; unique for that merchant |
| `customer_name` | `VARCHAR(200)` | Required |
| `customer_email` | `VARCHAR(254)` | Required |
| `order_date` | `TIMESTAMPTZ` | Required |
| `total_amount` | `NUMERIC(12,2)` | Required; zero or greater |
| `currency` | `CHAR(3)` | Required |
| `status` | `VARCHAR(30)` | Required; team agrees the allowed statuses |
| `tracking_number` | `VARCHAR(120)` | Optional |
| `created_at` | `TIMESTAMPTZ` | Required |
| `updated_at` | `TIMESTAMPTZ` | Required |

Each order belongs to one merchant. An order can have many return/exchange requests, refunds, and support tickets. Use a unique constraint on `(merchant_id, external_order_number)` so different merchants may use the same order number.

## Returns and exchanges

Both request types use one table. The `request_type` column says whether the customer asked for a return or an exchange.

| Column | Type | Key / rule |
|---|---|---|
| `id` | `UUID` | Primary key |
| `merchant_id` | `UUID` | Required foreign key to `merchants.id` |
| `order_id` | `UUID` | Required foreign key to `orders.id` |
| `request_type` | `VARCHAR(10)` | Required; `return` or `exchange` |
| `reason` | `TEXT` | Required |
| `status` | `VARCHAR(20)` | Required; team agrees the allowed statuses |
| `requested_at` | `TIMESTAMPTZ` | Required |
| `updated_at` | `TIMESTAMPTZ` | Required |

Each request belongs to one merchant and one order. An order can have many requests. A request can be linked to refunds.

## Refunds

Stores the review and outcome of a refund request. It does not send money or connect to a payment provider.

| Column | Type | Key / rule |
|---|---|---|
| `id` | `UUID` | Primary key |
| `merchant_id` | `UUID` | Required foreign key to `merchants.id` |
| `order_id` | `UUID` | Required foreign key to `orders.id` |
| `return_id` | `UUID` | Optional foreign key to `returns.id` |
| `amount` | `NUMERIC(12,2)` | Required; greater than zero |
| `currency` | `CHAR(3)` | Required |
| `status` | `VARCHAR(20)` | Required; `requested`, `approved`, `rejected`, or `recorded` |
| `requested_at` | `TIMESTAMPTZ` | Required |
| `updated_at` | `TIMESTAMPTZ` | Required |

A refund belongs to one merchant and one order. It may also refer to a return/exchange request. An order or request can have many refunds. The backend checks that linked records belong to the same merchant and order. `recorded` means staff recorded the outcome; it does not mean a payment was processed.

## Customer support tickets

Stores customer support conversations and their status.

| Column | Type | Key / rule |
|---|---|---|
| `id` | `UUID` | Primary key |
| `merchant_id` | `UUID` | Required foreign key to `merchants.id` |
| `order_id` | `UUID` | Optional foreign key to `orders.id` |
| `assigned_to_user_id` | `UUID` | Optional foreign key to `users.id` |
| `customer_name` | `VARCHAR(200)` | Required |
| `customer_email` | `VARCHAR(254)` | Required |
| `subject` | `VARCHAR(200)` | Required |
| `description` | `TEXT` | Required |
| `status` | `VARCHAR(20)` | Required; team agrees the allowed statuses |
| `created_at` | `TIMESTAMPTZ` | Required |
| `updated_at` | `TIMESTAMPTZ` | Required |

Each ticket belongs to one merchant. A ticket may concern one order and may be assigned to one user. A merchant, order, or assigned user can have many tickets. The backend checks that an assigned user and linked order are from the ticket's merchant.

## Merchant data separation

Every order, return, refund, and support ticket has a required `merchant_id` foreign key. Merchant users also have a `merchant_id`. When a merchant signs in, the backend gets the merchant ID from that user's account and uses it to filter every read and write. It checks that linked orders, requests, and assigned users belong to that same merchant. It must not use a merchant ID sent by the browser to decide ownership.

This keeps the database structure straightforward: normal primary keys and foreign keys connect records, and a merchant ID filter plus ownership checks in the backend enforces the project rule. Platform admins manage merchant accounts; admin access alone does not grant access to merchants' operational records.

## Analytics and reports

Reports can be calculated from existing data: order totals and counts from `orders`, return counts from `returns`, and refund totals and statuses from `refunds`. Filter results by the signed-in merchant's ID. The MVP does not need separate analytics tables.
