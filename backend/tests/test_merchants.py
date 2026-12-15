from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.api.routes.merchants import router as merchants_router
from app.core.security import create_access_token
from app.db.session import get_db
from app.models import Merchant, User


@pytest.fixture
def merchant_client(db_session, monkeypatch):
    """Build the merchant API with the test database and the real auth dependency."""
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-key-with-32-characters-minimum")
    test_app = FastAPI()
    test_app.include_router(merchants_router, prefix="/api/v1/merchants")
    session_factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    def get_test_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    test_app.dependency_overrides[get_db] = get_test_db
    with TestClient(test_app) as client:
        yield client


def make_user(db_session, role: str) -> User:
    merchant_id = None
    if role == "merchant":
        merchant = Merchant(name="A merchant account")
        db_session.add(merchant)
        db_session.flush()
        merchant_id = merchant.id

    user = User(
        merchant_id=merchant_id,
        email=f"{role}-{uuid4()}@example.com",
        password_hash="not-used-by-these-tests",
        role=role,
    )
    db_session.add(user)
    db_session.commit()
    return user


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


def test_merchant_endpoints_require_platform_admin(merchant_client, db_session):
    merchant_user = make_user(db_session, "merchant")
    headers = auth_headers(merchant_user)
    merchant_id = merchant_user.merchant_id

    assert merchant_client.get("/api/v1/merchants", headers=headers).status_code == 403
    assert merchant_client.post(
        "/api/v1/merchants", json={"name": "New shop"}, headers=headers
    ).status_code == 403
    assert merchant_client.get(
        f"/api/v1/merchants/{merchant_id}", headers=headers
    ).status_code == 403
    assert merchant_client.patch(
        f"/api/v1/merchants/{merchant_id}",
        json={"is_active": False},
        headers=headers,
    ).status_code == 403


def test_merchant_endpoints_require_authentication(merchant_client):
    assert merchant_client.get("/api/v1/merchants").status_code == 401


def test_platform_admin_can_create_list_view_update_and_deactivate_merchant(
    merchant_client, db_session
):
    admin = make_user(db_session, "platform_admin")
    headers = auth_headers(admin)

    create_response = merchant_client.post(
        "/api/v1/merchants", json={"name": "  Example Shop  "}, headers=headers
    )
    assert create_response.status_code == 201
    merchant = create_response.json()
    assert merchant["name"] == "Example Shop"
    assert merchant["is_active"] is True
    assert "created_at" in merchant
    merchant_id = merchant["id"]

    list_response = merchant_client.get("/api/v1/merchants", headers=headers)
    assert list_response.status_code == 200
    assert [item["id"] for item in list_response.json()] == [merchant_id]

    detail_response = merchant_client.get(
        f"/api/v1/merchants/{merchant_id}", headers=headers
    )
    assert detail_response.status_code == 200
    assert detail_response.json()["name"] == "Example Shop"

    update_response = merchant_client.patch(
        f"/api/v1/merchants/{merchant_id}",
        json={"name": "Updated Shop"},
        headers=headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Shop"

    merchant_user = User(
        merchant_id=UUID(merchant_id),
        email="linked-merchant-user@example.com",
        password_hash="not-used-by-these-tests",
        role="merchant",
    )
    db_session.add(merchant_user)
    db_session.commit()

    deactivate_response = merchant_client.patch(
        f"/api/v1/merchants/{merchant_id}",
        json={"is_active": False},
        headers=headers,
    )
    assert deactivate_response.status_code == 200
    assert deactivate_response.json()["is_active"] is False

    activate_response = merchant_client.patch(
        f"/api/v1/merchants/{merchant_id}",
        json={"is_active": True},
        headers=headers,
    )
    assert activate_response.status_code == 200
    assert activate_response.json()["is_active"] is True

    saved_merchant = db_session.get(Merchant, UUID(merchant_id))
    assert saved_merchant is not None
    assert saved_merchant.name == "Updated Shop"
    assert saved_merchant.is_active is True
    assert db_session.get(User, merchant_user.id).merchant_id == saved_merchant.id


@pytest.mark.parametrize("payload", [{"name": "   "}, {"name": "x" * 151}])
def test_create_validates_merchant_name(merchant_client, db_session, payload):
    admin = make_user(db_session, "platform_admin")

    response = merchant_client.post(
        "/api/v1/merchants", json=payload, headers=auth_headers(admin)
    )

    assert response.status_code == 422


@pytest.mark.parametrize("payload", [{}, {"name": None}, {"is_active": None}])
def test_patch_requires_valid_updates(merchant_client, db_session, payload):
    admin = make_user(db_session, "platform_admin")
    merchant = Merchant(name="Example Shop")
    db_session.add(merchant)
    db_session.commit()

    response = merchant_client.patch(
        f"/api/v1/merchants/{merchant.id}",
        json=payload,
        headers=auth_headers(admin),
    )

    assert response.status_code == 422


def test_missing_merchant_returns_not_found(merchant_client, db_session):
    admin = make_user(db_session, "platform_admin")

    response = merchant_client.get(
        f"/api/v1/merchants/{uuid4()}", headers=auth_headers(admin)
    )

    assert response.status_code == 404
