"""Create the university demo tenant on an explicitly configured database."""

import argparse
import os
import sys
import warnings
from collections.abc import Callable
from getpass import GetPassWarning, getpass
from uuid import UUID

from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.db.url import normalize_database_url
from app.models import Merchant, User


DEMO_EMAIL = "university-demo@example.com"
DEMO_MERCHANT_NAME = "University Submission Demo Merchant"
# A fixed primary key makes repeated runs safe without treating names as unique.
DEMO_MERCHANT_ID = UUID("64565e4a-f5f5-4b2a-9393-5b0b708409bf")


class ProvisioningError(Exception):
    """An operator-facing error that contains no database or password values."""


def provision_demo_account(db: Session, read_password: Callable[[], str]) -> bool:
    """Stage both inserts, or return False for an existing intact demo account."""
    merchant = db.get(Merchant, DEMO_MERCHANT_ID)
    users = db.scalars(select(User).where(func.lower(User.email) == DEMO_EMAIL)).all()

    if merchant is not None or users:
        if (
            merchant is not None
            and merchant.name == DEMO_MERCHANT_NAME
            and merchant.is_active
            and len(users) == 1
            and users[0].email == DEMO_EMAIL
            and users[0].role == "merchant"
            and users[0].merchant_id == merchant.id
        ):
            return False
        raise ProvisioningError(
            "The demo identifiers conflict with existing records or the demo merchant is inactive. "
            "No records were changed."
        )

    password = read_password()
    if len(password.strip()) < 16:
        raise ProvisioningError("Choose a demo password with at least 16 characters.")

    merchant = Merchant(id=DEMO_MERCHANT_ID, name=DEMO_MERCHANT_NAME, is_active=True)
    db.add(
        User(
            email=DEMO_EMAIL,
            password_hash=get_password_hash(password),
            role="merchant",
            merchant=merchant,
        )
    )
    return True


def prompt_for_password() -> str:
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        password = getpass("New demo password: ")
        confirmation = getpass("Confirm demo password: ")
    if password != confirmation:
        raise ProvisioningError("The demo passwords did not match.")
    return password


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="Insert the demo account into DATABASE_URL."
    )
    if not parser.parse_args().apply:
        parser.error("Verify the target database and pass --apply to proceed.")

    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        print("Set DATABASE_URL explicitly for the intended PostgreSQL database.", file=sys.stderr)
        return 1

    try:
        url = make_url(normalize_database_url(database_url))
        if url.drivername != "postgresql+psycopg":
            raise ProvisioningError("DATABASE_URL must be a PostgreSQL connection URL.")
        engine = create_engine(url, hide_parameters=True)
        try:
            with Session(engine) as db, db.begin():
                created = provision_demo_account(db, prompt_for_password)
        finally:
            engine.dispose()
    except ProvisioningError as error:
        print(error, file=sys.stderr)
        return 1
    except (GetPassWarning, EOFError, KeyboardInterrupt):
        print("Provisioning cancelled. Use an interactive terminal for hidden password entry.", file=sys.stderr)
        return 1
    except IntegrityError:
        print(
            "The insert conflicted with an existing record. The transaction was rolled back. "
            "Check the demo identifiers or retry if another operator just ran the command.",
            file=sys.stderr,
        )
        return 1
    except (SQLAlchemyError, ValueError):
        print("Database operation failed. Check the connection, permissions, and schema.", file=sys.stderr)
        return 1

    if created:
        print(f"Created demo merchant and user ({DEMO_EMAIL}).")
    else:
        print(f"Demo account already exists ({DEMO_EMAIL}). No changes made.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
