from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Merchant, Order, Return, User


def test_merchant_user_has_merchant_and_admin_does_not(db_session):
    merchant = Merchant(name="Example Shop")
    db_session.add(merchant)
    db_session.flush()

    merchant_user = User(
        merchant_id=merchant.id,
        email="staff@example.com",
        password_hash="hashed-password",
        role="merchant",
    )
    platform_admin = User(
        merchant_id=None,
        email="admin@example.com",
        password_hash="hashed-password",
        role="platform_admin",
    )
    db_session.add_all([merchant_user, platform_admin])
    db_session.commit()

    assert merchant_user.merchant_id == merchant.id
    assert platform_admin.merchant_id is None


@pytest.mark.parametrize(
    "role, merchant_id",
    [("merchant", None), ("platform_admin", uuid4())],
)
def test_user_role_must_match_merchant_link(db_session, role, merchant_id):
    user = User(
        merchant_id=merchant_id,
        email=f"{role}-{uuid4()}@example.com",
        password_hash="hashed-password",
        role=role,
    )
    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_order_return_relationships_and_merchant_order_number_uniqueness(db_session):
    merchant = Merchant(name="Example Shop")
    db_session.add(merchant)
    db_session.flush()
    order = Order(
        merchant_id=merchant.id,
        external_order_number="ORD-1",
        customer_name="Customer",
        customer_email="customer@example.com",
        order_date=datetime.now(timezone.utc),
        total_amount=Decimal("25.00"),
        currency="USD",
        status="processing",
    )
    request = Return(
        merchant_id=merchant.id,
        order=order,
        request_type="return",
        reason="Wrong size",
        status="requested",
    )
    db_session.add_all([order, request])
    db_session.commit()

    assert request.order.id == order.id
    assert order.returns == [request]

    duplicate = Order(
        merchant_id=merchant.id,
        external_order_number="ORD-1",
        customer_name="Another Customer",
        customer_email="another@example.com",
        order_date=datetime.now(timezone.utc),
        total_amount=Decimal("5.00"),
        currency="USD",
        status="processing",
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_order_amount_must_not_be_negative(db_session):
    merchant = Merchant(name="Example Shop")
    db_session.add(merchant)
    db_session.flush()
    order = Order(
        merchant_id=merchant.id,
        external_order_number="ORD-NEGATIVE",
        customer_name="Customer",
        customer_email="customer@example.com",
        order_date=datetime.now(timezone.utc),
        total_amount=Decimal("-1.00"),
        currency="USD",
        status="processing",
    )
    db_session.add(order)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_database_dependency_closes_session(monkeypatch):
    from app.db import session as database_module

    class FakeSession:
        closed = False

        def close(self):
            self.closed = True

    fake_session = FakeSession()
    monkeypatch.setattr(database_module, "SessionLocal", lambda: fake_session)
    dependency = database_module.get_db()

    assert next(dependency) is fake_session
    dependency.close()

    assert fake_session.closed
