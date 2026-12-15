from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Merchant, Order, User


@pytest.fixture
def orders_client(db_session, monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "test-only-signing-key-with-32-characters-minimum"
    )
    session_factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    def get_test_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def add_merchant_user(db_session, merchant_name: str = "Example Shop") -> User:
    merchant = Merchant(name=merchant_name)
    db_session.add(merchant)
    db_session.flush()
    user = User(
        merchant_id=merchant.id,
        email=f"merchant-{uuid4()}@example.com",
        password_hash="test-hash",
        role="merchant",
    )
    db_session.add(user)
    db_session.commit()
    return user


def add_platform_admin(db_session) -> User:
    user = User(
        merchant_id=None,
        email=f"admin-{uuid4()}@example.com",
        password_hash="test-hash",
        role="platform_admin",
    )
    db_session.add(user)
    db_session.commit()
    return user


def token_headers(user: User) -> dict[str, str]:
    token = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


def order_payload(**overrides) -> dict:
    payload = {
        "external_order_number": "SHOP-1001",
        "customer_name": "Alex Example",
        "customer_email": "alex@example.com",
        "order_date": "2025-01-10T12:00:00+00:00",
        "total_amount": "42.50",
        "currency": "EUR",
        "status": "pending",
        "tracking_number": None,
    }
    payload.update(overrides)
    return payload


def add_order(
    db_session,
    merchant_id,
    order_number: str,
    order_date: datetime,
    order_status: str,
) -> Order:
    order = Order(
        merchant_id=merchant_id,
        external_order_number=order_number,
        customer_name="Alex Example",
        customer_email="alex@example.com",
        order_date=order_date,
        total_amount=Decimal("42.50"),
        currency="EUR",
        status=order_status,
    )
    db_session.add(order)
    db_session.commit()
    return order


def test_create_order_assigns_merchant_and_lists_only_own_orders(
    orders_client, db_session
):
    merchant_user = add_merchant_user(db_session)
    other_user = add_merchant_user(db_session, "Other Shop")

    response = orders_client.post(
        "/api/v1/orders",
        json=order_payload(),
        headers=token_headers(merchant_user),
    )

    assert response.status_code == 201
    assert response.json()["merchant_id"] == str(merchant_user.merchant_id)

    other_order = add_order(
        db_session,
        other_user.merchant_id,
        "OTHER-1001",
        datetime(2025, 1, 10, tzinfo=timezone.utc),
        "processing",
    )
    list_response = orders_client.get(
        "/api/v1/orders",
        headers=token_headers(merchant_user),
    )

    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert len(list_response.json()["items"]) == 1
    assert list_response.json()["items"][0]["id"] != str(other_order.id)


def test_create_order_rejects_client_supplied_merchant_id(orders_client, db_session):
    merchant_user = add_merchant_user(db_session)
    other_user = add_merchant_user(db_session, "Other Shop")

    response = orders_client.post(
        "/api/v1/orders",
        json=order_payload(merchant_id=str(other_user.merchant_id)),
        headers=token_headers(merchant_user),
    )

    assert response.status_code == 422


def test_get_and_patch_cannot_access_another_merchants_order(
    orders_client, db_session
):
    first_user = add_merchant_user(db_session)
    second_user = add_merchant_user(db_session, "Other Shop")
    other_order = add_order(
        db_session,
        second_user.merchant_id,
        "OTHER-1001",
        datetime(2025, 1, 10, tzinfo=timezone.utc),
        "processing",
    )
    headers = token_headers(first_user)

    get_response = orders_client.get(
        f"/api/v1/orders/{other_order.id}", headers=headers
    )
    patch_response = orders_client.patch(
        f"/api/v1/orders/{other_order.id}",
        json={"status": "shipped"},
        headers=headers,
    )

    assert get_response.status_code == 404
    assert patch_response.status_code == 404


def test_patch_updates_order_fields_and_rejects_owner_changes(
    orders_client, db_session
):
    merchant_user = add_merchant_user(db_session)
    create_response = orders_client.post(
        "/api/v1/orders",
        json=order_payload(),
        headers=token_headers(merchant_user),
    )
    order_id = create_response.json()["id"]

    patch_response = orders_client.patch(
        f"/api/v1/orders/{order_id}",
        json={"status": "shipped", "tracking_number": "TRACK-123"},
        headers=token_headers(merchant_user),
    )
    owner_change_response = orders_client.patch(
        f"/api/v1/orders/{order_id}",
        json={"merchant_id": str(uuid4())},
        headers=token_headers(merchant_user),
    )

    assert patch_response.status_code == 200
    assert patch_response.json()["status"] == "shipped"
    assert patch_response.json()["tracking_number"] == "TRACK-123"
    assert owner_change_response.status_code == 422


def test_list_supports_pagination_status_and_date_filters(orders_client, db_session):
    merchant_user = add_merchant_user(db_session)
    add_order(
        db_session,
        merchant_user.merchant_id,
        "ORDER-1",
        datetime(2025, 1, 1, 12, tzinfo=timezone.utc),
        "pending",
    )
    add_order(
        db_session,
        merchant_user.merchant_id,
        "ORDER-2",
        datetime(2025, 1, 2, 12, tzinfo=timezone.utc),
        "shipped",
    )
    add_order(
        db_session,
        merchant_user.merchant_id,
        "ORDER-3",
        datetime(2025, 1, 3, 12, tzinfo=timezone.utc),
        "shipped",
    )

    response = orders_client.get(
        "/api/v1/orders",
        params={
            "page": 2,
            "page_size": 1,
            "status": "shipped",
            "date_from": "2025-01-02",
            "date_to": "2025-01-03",
        },
        headers=token_headers(merchant_user),
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert response.json()["page"] == 2
    assert response.json()["items"][0]["external_order_number"] == "ORDER-2"


@pytest.mark.parametrize(
    "overrides",
    [
        {"total_amount": "-1.00"},
        {"customer_email": "not-an-email"},
        {"status": "in_transit"},
        {"order_date": "2025-01-10T12:00:00"},
    ],
)
def test_create_order_validates_fields(orders_client, db_session, overrides):
    merchant_user = add_merchant_user(db_session)

    response = orders_client.post(
        "/api/v1/orders",
        json=order_payload(**overrides),
        headers=token_headers(merchant_user),
    )

    assert response.status_code == 422


def test_duplicate_order_number_conflict_is_merchant_scoped(
    orders_client, db_session
):
    first_user = add_merchant_user(db_session)
    second_user = add_merchant_user(db_session, "Other Shop")
    headers = token_headers(first_user)
    first_response = orders_client.post(
        "/api/v1/orders", json=order_payload(), headers=headers
    )
    duplicate_response = orders_client.post(
        "/api/v1/orders", json=order_payload(), headers=headers
    )
    other_merchant_response = orders_client.post(
        "/api/v1/orders",
        json=order_payload(),
        headers=token_headers(second_user),
    )

    assert first_response.status_code == 201
    assert duplicate_response.status_code == 409
    assert other_merchant_response.status_code == 201


def test_orders_require_merchant_authentication(orders_client, db_session):
    admin = add_platform_admin(db_session)

    missing_auth_response = orders_client.get("/api/v1/orders")
    admin_response = orders_client.get(
        "/api/v1/orders", headers=token_headers(admin)
    )

    assert missing_auth_response.status_code == 401
    assert admin_response.status_code == 403
