# Database Session for Backend Integration

The backend database implementation follows `docs/database-design.md`. Authentication can import the user model and the FastAPI session dependency as follows:

```python
from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import User


def find_user_by_email(email: str, db: Session = Depends(get_db)) -> User | None:
    return db.query(User).filter(User.email == email).first()
```

The `User` fields are `id`, `merchant_id`, `email`, `password_hash`, `role`, `created_at`, and `updated_at`. Roles are the strings `merchant` and `platform_admin`. The database check constraint requires a merchant ID for merchant users and forbids one for platform admins.

`get_db` opens a SQLAlchemy `SessionLocal` session for a request and closes it when the request finishes. Authentication code should not keep the session globally. Use the same dependency in routes or services and commit explicitly after database writes.

Operational records each have a `merchant_id`. As described in the database design, services must derive this ID from the authenticated merchant user and verify linked orders, returns, and assigned users belong to that same merchant. The schema retains the design's simple foreign keys and does not add composite ownership constraints.
