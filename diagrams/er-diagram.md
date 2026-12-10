# Entity Relationship Diagram

This diagram shows the MVP tables and their relationships. Each operational record has a `merchant_id`; the backend checks that linked records belong to that merchant.

```mermaid
erDiagram
    MERCHANTS {
        uuid id PK
        varchar name
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    USERS {
        uuid id PK
        uuid merchant_id FK "nullable for platform_admin"
        varchar email UK
        text password_hash
        varchar role "platform_admin or merchant"
        timestamptz created_at
        timestamptz updated_at
    }

    ORDERS {
        uuid id PK
        uuid merchant_id FK
        varchar external_order_number
        varchar customer_name
        varchar customer_email
        timestamptz order_date
        numeric total_amount
        char currency
        varchar status
        varchar tracking_number "optional"
        timestamptz created_at
        timestamptz updated_at
    }

    RETURNS {
        uuid id PK
        uuid merchant_id FK
        uuid order_id FK
        varchar request_type "return or exchange"
        text reason
        varchar status
        timestamptz requested_at
        timestamptz updated_at
    }

    REFUNDS {
        uuid id PK
        uuid merchant_id FK
        uuid order_id FK
        uuid return_id FK "optional"
        numeric amount
        char currency
        varchar status
        timestamptz requested_at
        timestamptz updated_at
    }

    SUPPORT_TICKETS {
        uuid id PK
        uuid merchant_id FK
        uuid order_id FK "optional"
        uuid assigned_to_user_id FK "optional"
        varchar customer_name
        varchar customer_email
        varchar subject
        text description
        varchar status
        timestamptz created_at
        timestamptz updated_at
    }

    MERCHANTS ||--o{ USERS : has
    MERCHANTS ||--o{ ORDERS : owns
    MERCHANTS ||--o{ RETURNS : owns
    MERCHANTS ||--o{ REFUNDS : owns
    MERCHANTS ||--o{ SUPPORT_TICKETS : owns
    ORDERS ||--o{ RETURNS : has_requests
    ORDERS ||--o{ REFUNDS : has
    RETURNS o|--o{ REFUNDS : may_have
    ORDERS o|--o{ SUPPORT_TICKETS : concerns
    USERS o|--o{ SUPPORT_TICKETS : assigned_to
```

`platform_admin` users have no merchant relationship. They manage merchant accounts; the architecture does not give them operational record access by default. Foreign keys use each referenced record's primary key. The backend checks that linked records and users have the same merchant ID.
