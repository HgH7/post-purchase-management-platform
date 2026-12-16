from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Merchant, Order, Refund, Return, User


REFUNDS_URL = "/api/v1/refunds"


@pytest.fixture
def client(db_session, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-key-with-32-characters-minimum")
    session_factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    def get_test_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    monkeypatch.setitem(app.dependency_overrides, get_db, get_test_db)
    with TestClient(app) as test_client:
        yield test_client


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


def add_merchant_order(db_session, name: str, currency: str = "EUR") -> tuple[User, Order]:
    merchant = Merchant(name=name)
    user = User(
        merchant=merchant,
        email=f"{name}-{uuid4()}@example.com",
        password_hash="unused-test-hash",
        role="merchant",
    )
    order = Order(
        merchant=merchant,
        external_order_number=f"{name}-001",
        customer_name="Test Customer",
        customer_email="customer@example.com",
        order_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
        total_amount=Decimal("75.00"),
        currency=currency,
        status="delivered",
    )
    db_session.add_all([user, order])
    db_session.commit()
    return user, order


def add_return(db_session, user: User, order: Order) -> Return:
    request = Return(
        merchant_id=user.merchant_id,
        order_id=order.id,
        request_type="return",
        reason="Wrong size",
        status="requested",
    )
    db_session.add(request)
    db_session.commit()
    return request


def refund_payload(order: Order, **changes) -> dict:
    return {
        "order_id": str(order.id),
        "amount": "25.50",
        "currency": order.currency,
        **changes,
    }


def test_create_read_and_update_refund_statuses(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    request = add_return(db_session, user, order)
    headers = auth_headers(user)

    created = client.post(
        REFUNDS_URL,
        headers=headers,
        json=refund_payload(order, return_id=str(request.id), currency="eur"),
    )

    assert created.status_code == 201
    refund = created.json()
    assert refund["merchant_id"] == str(user.merchant_id)
    assert refund["order_id"] == str(order.id)
    assert refund["order_number"] == order.external_order_number
    assert refund["return_id"] == str(request.id)
    assert refund["amount"] == "25.50"
    assert refund["currency"] == "EUR"
    assert refund["status"] == "requested"
    assert refund["requested_at"]

    path = f"{REFUNDS_URL}/{refund['id']}"
    assert client.get(path, headers=headers).json() == refund

    for status in ("approved", "rejected", "recorded", "requested"):
        response = client.patch(path, headers=headers, json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status

    stored = db_session.get(Refund, UUID(refund["id"]))
    assert stored.merchant_id == user.merchant_id
    assert stored.order_id == order.id
    assert stored.return_id == request.id
    assert stored.amount == Decimal("25.50")
    assert stored.currency == "EUR"
    assert stored.status == "requested"


def test_list_paginates_filters_and_hides_other_merchants(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    other_user, other_order = add_merchant_order(db_session, "other")
    headers = auth_headers(user)

    first = client.post(REFUNDS_URL, headers=headers, json=refund_payload(order)).json()
    second = client.post(REFUNDS_URL, headers=headers, json=refund_payload(order, amount="10.00")).json()
    client.patch(f"{REFUNDS_URL}/{first['id']}", headers=headers, json={"status": "approved"})
    other_refund = client.post(
        REFUNDS_URL,
        headers=auth_headers(other_user),
        json=refund_payload(other_order),
    ).json()

    response = client.get(REFUNDS_URL, headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert {row["id"] for row in response.json()["items"]} == {first["id"], second["id"]}

    response = client.get(
        REFUNDS_URL,
        headers=headers,
        params={"status": "approved", "order_id": str(order.id), "page": 1, "page_size": 1},
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert [row["id"] for row in response.json()["items"]] == [first["id"]]

    other_path = f"{REFUNDS_URL}/{other_refund['id']}"
    assert client.get(other_path, headers=headers).status_code == 404
    assert client.patch(other_path, headers=headers, json={"status": "rejected"}).status_code == 404
    assert client.get(other_path, headers=auth_headers(other_user)).status_code == 200


def test_create_requires_owned_order_and_optional_return_for_same_order(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    other_user, other_order = add_merchant_order(db_session, "other")
    other_return = add_return(db_session, other_user, other_order)
    same_merchant_other_order = Order(
        merchant_id=user.merchant_id,
        external_order_number="shop-002",
        customer_name="Other customer",
        customer_email="other@example.com",
        order_date=datetime(2025, 1, 2, tzinfo=timezone.utc),
        total_amount=Decimal("20.00"),
        currency="EUR",
        status="delivered",
    )
    db_session.add(same_merchant_other_order)
    db_session.flush()
    same_merchant_other_order_return = add_return(db_session, user, same_merchant_other_order)
    headers = auth_headers(user)

    cross_order = client.post(
        REFUNDS_URL,
        headers=headers,
        json=refund_payload(order, order_id=str(other_order.id)),
    )
    missing_order = client.post(
        REFUNDS_URL,
        headers=headers,
        json=refund_payload(order, order_id=str(uuid4())),
    )
    cross_merchant_return = client.post(
        REFUNDS_URL,
        headers=headers,
        json=refund_payload(order, return_id=str(other_return.id)),
    )
    different_order_return = client.post(
        REFUNDS_URL,
        headers=headers,
        json=refund_payload(order, return_id=str(same_merchant_other_order_return.id)),
    )

    assert cross_order.status_code == 404
    assert missing_order.status_code == 404
    assert cross_merchant_return.status_code == 404
    assert different_order_return.status_code == 404
    assert db_session.query(Refund).count() == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": "0"},
        {"amount": "-2.00"},
        {"amount": "1.999"},
        {"amount": "10000000000.00"},
        {"currency": "US"},
        {"currency": "USDT"},
        {"currency": "12$"},
        {"currency": "USD"},
        {"merchant_id": str(uuid4())},
        {"status": "approved"},
    ],
)
def test_create_validates_amount_currency_and_rejects_extra_fields(
    client, db_session, changes
):
    user, order = add_merchant_order(db_session, "shop")

    response = client.post(
        REFUNDS_URL,
        headers=auth_headers(user),
        json=refund_payload(order, **changes),
    )

    assert response.status_code == 422
    assert db_session.query(Refund).count() == 0


def test_patch_accepts_only_supported_status(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    headers = auth_headers(user)
    created = client.post(REFUNDS_URL, headers=headers, json=refund_payload(order)).json()
    path = f"{REFUNDS_URL}/{created['id']}"

    for changes in ({}, {"status": None}, {"status": "completed"}, {"status": "approved", "amount": "1.00"}):
        assert client.patch(path, headers=headers, json=changes).status_code == 422

    assert client.get(path, headers=headers).json()["status"] == "requested"
    assert client.get(REFUNDS_URL, headers=headers, params={"status": "unknown"}).status_code == 422


def test_refunds_require_an_active_merchant(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    admin = User(
        email=f"admin-{uuid4()}@example.com",
        password_hash="unused-test-hash",
        role="platform_admin",
    )
    db_session.add(admin)
    db_session.commit()

    assert client.get(REFUNDS_URL).status_code == 401
    assert client.get(REFUNDS_URL, headers=auth_headers(admin)).status_code == 403
    assert client.post(REFUNDS_URL, headers=auth_headers(admin), json=refund_payload(order)).status_code == 403

    user.merchant.is_active = False
    db_session.commit()
    assert client.get(REFUNDS_URL, headers=auth_headers(user)).status_code == 401
