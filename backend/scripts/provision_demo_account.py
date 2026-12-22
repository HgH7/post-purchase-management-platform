"""Provision or update a synthetic merchant demo account.

Run with DATABASE_URL pointing to the authorized target database. The password
is read from DEMO_PASSWORD or entered interactively and is never printed.
"""

import argparse
import getpass
import os

from sqlalchemy import func

from app.core.security import get_password_hash
from app.db.session import SessionLocal
from app.models import Merchant, User


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--merchant-name", default="Demo Merchant")
    args = parser.parse_args()

    email = args.email.strip().lower()
    if not email:
        parser.error("--email must not be empty")

    password = os.getenv("DEMO_PASSWORD")
    if not password:
        password = getpass.getpass("Demo account password: ")
    if not password:
        parser.error("A demo account password is required")

    db = SessionLocal()
    try:
        merchant = (
            db.query(Merchant)
            .filter(func.lower(Merchant.name) == args.merchant_name.lower())
            .first()
        )
        if merchant is None:
            merchant = Merchant(name=args.merchant_name, is_active=True)
            db.add(merchant)
            db.flush()
        else:
            merchant.is_active = True

        user = db.query(User).filter(func.lower(User.email) == email).first()
        if user is None:
            user = User(
                merchant_id=merchant.id,
                email=email,
                password_hash=get_password_hash(password),
                role="merchant",
            )
            db.add(user)
        else:
            if user.role == "platform_admin" and user.merchant_id is None:
                raise RuntimeError(
                    "Refusing to convert a platform_admin account; use a unique demo email"
                )
            user.merchant_id = merchant.id
            user.role = "merchant"
            user.password_hash = get_password_hash(password)

        db.commit()
        print(f"Provisioned demo account for {email} in merchant '{merchant.name}'.")
        print("The password was not printed.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
