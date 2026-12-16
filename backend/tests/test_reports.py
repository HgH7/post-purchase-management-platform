from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Merchant, Order, Refund, Return, SupportTicket, User


@pytest.fixture
def reports_client(db_session, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-key-with-32-characters-minimum")
    sessions = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    def get_test_db():
        with sessions() as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, get_test_db)
    with TestClient(app) as client:
        yield client


def add_user(db, merchant_name):
    merchant = Merchant(name=merchant_name)
    user = User(merchant=merchant, email=f"{merchant_name}-{uuid4()}@example.com", password_hash="unused", role="merchant")
    db.add_all([merchant, user])
    db.flush()
    return user


def headers(user):
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


def add_order(db, user, number, when, amount="12.50", currency="EUR", status="delivered"):
    order = Order(
        merchant_id=user.merchant_id, external_order_number=number,
        customer_name="Customer", customer_email="customer@example.com",
        order_date=when, total_amount=Decimal(amount), currency=currency, status=status,
    )
    db.add(order)
    db.flush()
    return order


def test_summary_uses_real_rows_and_isolates_merchants(reports_client, db_session):
    owner = add_user(db_session, "owner")
    other = add_user(db_session, "other")
    order = add_order(db_session, owner, "OWN-1", datetime(2025, 2, 1, tzinfo=timezone.utc))
    add_order(db_session, other, "OTHER-1", datetime(2025, 2, 1, tzinfo=timezone.utc))
    db_session.add_all([
        Return(merchant_id=owner.merchant_id, order_id=order.id, request_type="return", reason="Damaged", status="requested"),
        Refund(merchant_id=owner.merchant_id, order_id=order.id, amount=Decimal("5.00"), currency="EUR", status="approved"),
        SupportTicket(merchant_id=owner.merchant_id, customer_name="C", customer_email="c@example.com", subject="Help", description="Question", status="open"),
        SupportTicket(merchant_id=owner.merchant_id, customer_name="C", customer_email="c@example.com", subject="Done", description="Resolved", status="resolved"),
        Return(merchant_id=other.merchant_id, order_id=db_session.query(Order).filter_by(merchant_id=other.merchant_id).one().id, request_type="return", reason="Other", status="requested"),
    ])
    db_session.commit()

    response = reports_client.get("/api/v1/reports/summary", headers=headers(owner))
    assert response.status_code == 200
    assert response.json() == {
        "total_orders": 1, "pending_returns": 1,
        "total_refunds": 1, "open_support_tickets": 1,
    }


def test_reports_aggregate_status_reason_currency_and_date_ranges(reports_client, db_session):
    owner = add_user(db_session, "report-shop")
    other = add_user(db_session, "other-report-shop")
    in_range = add_order(db_session, owner, "IN-1", datetime(2025, 3, 10, 8, tzinfo=timezone.utc), "20.00", "USD", "shipped")
    add_order(db_session, owner, "OUT-1", datetime(2025, 4, 10, tzinfo=timezone.utc), "99.00", "EUR", "delivered")
    foreign_order = add_order(db_session, other, "FOREIGN-1", datetime(2025, 3, 12, tzinfo=timezone.utc), "500.00", "USD", "shipped")
    db_session.add_all([
        Return(merchant_id=owner.merchant_id, order_id=in_range.id, request_type="return", reason="Wrong size", status="requested", requested_at=datetime(2025, 3, 11, tzinfo=timezone.utc)),
        Return(merchant_id=owner.merchant_id, order_id=in_range.id, request_type="exchange", reason="Wrong size", status="approved", requested_at=datetime(2025, 3, 12, tzinfo=timezone.utc)),
        Refund(merchant_id=owner.merchant_id, order_id=in_range.id, amount=Decimal("4.00"), currency="USD", status="recorded", requested_at=datetime(2025, 3, 13, tzinfo=timezone.utc)),
        Return(merchant_id=other.merchant_id, order_id=foreign_order.id, request_type="return", reason="Foreign", status="requested", requested_at=datetime(2025, 3, 12, tzinfo=timezone.utc)),
        Refund(merchant_id=other.merchant_id, order_id=foreign_order.id, amount=Decimal("500.00"), currency="USD", status="recorded", requested_at=datetime(2025, 3, 13, tzinfo=timezone.utc)),
    ])
    db_session.commit()
    params = {"date_from": "2025-03-01", "date_to": "2025-03-31"}

    orders = reports_client.get("/api/v1/reports/orders", headers=headers(owner), params=params).json()
    assert orders["total_orders"] == 1
    assert orders["sales_by_currency"] == [{"currency": "USD", "total": "20.00"}]
    assert orders["by_status"] == [{"status": "shipped", "count": 1}]
    returns = reports_client.get("/api/v1/reports/returns", headers=headers(owner), params=params).json()
    assert returns["total_returns"] == 2
    assert returns["by_status"] == [{"status": "approved", "count": 1}, {"status": "requested", "count": 1}]
    assert returns["by_reason"] == [{"reason": "Wrong size", "count": 2}]
    refunds = reports_client.get("/api/v1/reports/refunds", headers=headers(owner), params=params).json()
    assert refunds["total_refunds"] == 1
    assert refunds["amount_by_currency"] == [{"currency": "USD", "total": "4.00"}]


def test_reports_require_merchant_and_validate_dates(reports_client, db_session):
    owner = add_user(db_session, "auth-shop")
    # The API handles requests in a separate database session.
    db_session.commit()
    assert reports_client.get("/api/v1/reports/summary").status_code == 401
    assert reports_client.get(
        "/api/v1/reports/orders", headers=headers(owner),
        params={"date_from": "2025-05-02", "date_to": "2025-05-01"},
    ).status_code == 422
