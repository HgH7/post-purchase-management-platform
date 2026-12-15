from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Merchant, Order, Return, User


RETURNS_URL = "/api/v1/returns"


@pytest.fixture
def client(db_session, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-key-with-32-characters-minimum")
    sessions = sessionmaker(bind=db_session.get_bind())

    def get_test_db():
        with sessions() as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, get_test_db)
    with TestClient(app) as test_client:
        yield test_client


def auth_headers(user):
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


def add_merchant_order(db_session, name):
    merchant = Merchant(name=name)
    user = User(
        merchant=merchant,
        email=f"{name}@example.com",
        password_hash="unused-test-hash",
        role="merchant",
    )
    order = Order(
        merchant=merchant,
        external_order_number=f"{name}-001",
        customer_name="Test Customer",
        customer_email="customer@example.com",
        order_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
        total_amount=Decimal("25.00"),
        currency="USD",
        status="delivered",
    )
    db_session.add_all([user, order])
    db_session.commit()
    return user, order


def request_payload(order, **changes):
    return {
        "order_id": str(order.id),
        "request_type": "return",
        "reason": "Wrong size",
        **changes,
    }


@pytest.mark.parametrize("request_type", ["return", "exchange"])
def test_create_read_and_update_request(client, db_session, request_type):
    user, order = add_merchant_order(db_session, "shop")
    headers = auth_headers(user)

    created = client.post(
        RETURNS_URL,
        headers=headers,
        json=request_payload(order, request_type=request_type, reason=" Wrong size "),
    )

    assert created.status_code == 201
    request = created.json()
    assert request["order_number"] == order.external_order_number
    assert request["order_id"] == str(order.id)
    assert request["merchant_id"] == str(user.merchant_id)
    assert request["request_type"] == request_type
    assert request["reason"] == "Wrong size"
    assert request["status"] == "requested"
    assert request["requested_at"]
    assert request["updated_at"]

    path = f"{RETURNS_URL}/{request['id']}"
    assert client.get(path, headers=headers).json() == request

    updated = client.patch(path, headers=headers, json={"status": "approved"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "approved"
    assert updated.json()["requested_at"] == request["requested_at"]
    assert updated.json()["reason"] == request["reason"]
    assert client.get(path, headers=headers).json() == updated.json()

    stored = db_session.get(Return, UUID(request["id"]))
    assert stored.merchant_id == user.merchant_id
    assert stored.order_id == order.id
    assert stored.request_type == request_type
    assert stored.reason == "Wrong size"
    assert stored.status == "approved"


def test_list_filters_and_paginates_only_merchant_requests(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    other_user, other_order = add_merchant_order(db_session, "other")
    headers = auth_headers(user)
    older = client.post(RETURNS_URL, headers=headers, json=request_payload(order)).json()
    newer = client.post(RETURNS_URL, headers=headers, json=request_payload(order)).json()
    pending = client.post(RETURNS_URL, headers=headers, json=request_payload(order)).json()
    other = client.post(
        RETURNS_URL, headers=auth_headers(other_user), json=request_payload(other_order)
    ).json()
    for request, owner in [(older, user), (newer, user), (other, other_user)]:
        result = client.patch(
            f"{RETURNS_URL}/{request['id']}",
            headers=auth_headers(owner),
            json={"status": "completed"},
        )
        assert result.status_code == 200

    # Set distinct times so the pagination assertion is independent of clock resolution.
    older_row = db_session.get(Return, UUID(older["id"]))
    newer_row = db_session.get(Return, UUID(newer["id"]))
    older_row.requested_at = datetime(2025, 1, 1, tzinfo=timezone.utc)
    newer_row.requested_at = datetime(2025, 1, 2, tzinfo=timezone.utc)
    db_session.commit()

    response = client.get(RETURNS_URL, headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert {row["id"] for row in response.json()["items"]} == {
        older["id"], newer["id"], pending["id"],
    }

    response = client.get(
        RETURNS_URL, headers=headers, params={"order_id": str(order.id)}
    )
    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert all(row["order_id"] == str(order.id) for row in response.json()["items"])

    response = client.get(
        RETURNS_URL, headers=headers, params={"status": "completed", "page": 2, "page_size": 1}
    )
    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert response.json()["page"] == 2
    assert [row["id"] for row in response.json()["items"]] == [older["id"]]


def test_rejects_missing_and_cross_merchant_orders_and_requests(client, db_session):
    user, _ = add_merchant_order(db_session, "shop")
    other_user, other_order = add_merchant_order(db_session, "other")
    headers = auth_headers(user)
    other_headers = auth_headers(other_user)
    other_request = client.post(
        RETURNS_URL, headers=other_headers, json=request_payload(other_order)
    )
    assert other_request.status_code == 201
    other_path = f"{RETURNS_URL}/{other_request.json()['id']}"
    missing_path = f"{RETURNS_URL}/{uuid4()}"

    for order_id in (str(other_order.id), str(uuid4())):
        result = client.post(
            RETURNS_URL, headers=headers, json=request_payload(other_order, order_id=order_id)
        )
        assert result.status_code == 404

    for path in (other_path, missing_path):
        assert client.get(path, headers=headers).status_code == 404
        assert client.patch(path, headers=headers, json={"status": "rejected"}).status_code == 404

    assert client.get(other_path, headers=other_headers).json()["status"] == "requested"
    assert db_session.query(Return).count() == 1


def test_validates_create_update_and_filter_fields(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    headers = auth_headers(user)
    for changes in (
        {"reason": " \n "},
        {"request_type": "refund"},
        {"order_id": "invalid-uuid"},
        {"merchant_id": str(uuid4())},
        {"status": "approved"},
    ):
        response = client.post(RETURNS_URL, headers=headers, json=request_payload(order, **changes))
        assert response.status_code == 422
    assert db_session.query(Return).count() == 0

    created = client.post(RETURNS_URL, headers=headers, json=request_payload(order))
    path = f"{RETURNS_URL}/{created.json()['id']}"
    for changes in (
        {},
        {"status": None},
        {"status": "unknown"},
        {"status": "approved", "order_id": str(uuid4())},
        {"status": "approved", "merchant_id": str(uuid4())},
        {"status": "approved", "reason": "Changed reason"},
    ):
        assert client.patch(path, headers=headers, json=changes).status_code == 422

    assert client.get(path, headers=headers).json()["status"] == "requested"
    assert client.get(RETURNS_URL, headers=headers, params={"status": "unknown"}).status_code == 422


def test_only_active_merchants_can_access_returns(client, db_session):
    user, order = add_merchant_order(db_session, "shop")
    admin = User(email="admin@example.com", password_hash="unused-test-hash", role="platform_admin")
    db_session.add(admin)
    db_session.commit()

    assert client.get(RETURNS_URL).status_code == 401
    assert client.post(RETURNS_URL, headers=auth_headers(admin), json=request_payload(order)).status_code == 403

    headers = auth_headers(user)
    user.merchant.is_active = False
    db_session.commit()
    assert client.get(RETURNS_URL, headers=headers).status_code == 401
