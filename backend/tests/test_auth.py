from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import (
    require_merchant,
    require_merchant_owns_record,
    require_platform_admin,
)
from app.api.routes.auth import router as auth_router
from app.core.security import create_access_token, get_password_hash
from app.db.session import get_db
from app.models import Merchant, Order, User


@pytest.fixture
def auth_client(db_session, monkeypatch):
    """Build a small test app with the real auth routes and test DB session."""
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "test-only-signing-key-with-32-characters-minimum"
    )
    test_app = FastAPI()
    test_app.include_router(auth_router, prefix="/api/v1/auth")
    session_factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    def get_test_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    test_app.dependency_overrides[get_db] = get_test_db

    # These test-only routes exercise the same role dependencies as real modules.
    @test_app.get("/test/platform-admin")
    def platform_admin_route(user: User = Depends(require_platform_admin)):
        return {"role": user.role}

    @test_app.get("/test/merchant")
    def merchant_route(user: User = Depends(require_merchant)):
        return {"role": user.role, "merchant_id": str(user.merchant_id)}

    @test_app.get("/test/orders/{order_id}")
    def merchant_order_route(
        order_id: UUID,
        user: User = Depends(require_merchant),
        db: Session = Depends(get_db),
    ):
        order = (
            db.query(Order)
            .filter(Order.id == order_id, Order.merchant_id == user.merchant_id)
            .first()
        )
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found.")
        require_merchant_owns_record(user, order.merchant_id)
        return {"id": str(order.id)}

    with TestClient(test_app) as client:
        yield client


def add_merchant_user(db_session, email: str = "merchant@example.com") -> User:
    merchant = Merchant(name="Example Shop")
    db_session.add(merchant)
    db_session.flush()
    user = User(
        merchant_id=merchant.id,
        email=email,
        password_hash=get_password_hash("correct-password"),
        role="merchant",
    )
    db_session.add(user)
    db_session.commit()
    return user


def add_platform_admin(db_session) -> User:
    user = User(
        merchant_id=None,
        email=f"admin-{uuid4()}@example.com",
        password_hash=get_password_hash("correct-password"),
        role="platform_admin",
    )
    db_session.add(user)
    db_session.commit()
    return user


def login(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_successful_login_returns_token_and_safe_profile(auth_client, db_session):
    user = add_merchant_user(db_session)

    token = login(auth_client, user.email, "correct-password")
    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": str(user.id),
        "email": user.email,
        "role": "merchant",
        "merchant_id": str(user.merchant_id),
    }
    assert "password_hash" not in response.json()


def test_login_rejects_incorrect_password(auth_client, db_session):
    user = add_merchant_user(db_session)

    response = auth_client.post(
        "/api/v1/auth/login",
        data={"username": user.email, "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_login_rejects_unknown_user(auth_client):
    response = auth_client.post(
        "/api/v1/auth/login",
        data={"username": "unknown@example.com", "password": "some-password"},
    )

    assert response.status_code == 401


def test_current_user_rejects_invalid_token(auth_client):
    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    assert response.status_code == 401


def test_current_user_rejects_expired_token(auth_client, db_session):
    user = add_platform_admin(db_session)
    token = create_access_token(
        user.id, user.role, expires_delta=timedelta(seconds=-1)
    )

    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_current_user_requires_authentication(auth_client):
    response = auth_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_deactivated_merchant_cannot_use_existing_token(auth_client, db_session):
    user = add_merchant_user(db_session)
    token = create_access_token(user.id, user.role)
    user.merchant.is_active = False
    db_session.commit()

    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_role_dependencies_allow_only_the_matching_role(auth_client, db_session):
    admin = add_platform_admin(db_session)
    merchant = add_merchant_user(db_session)
    admin_token = create_access_token(admin.id, admin.role)
    merchant_token = create_access_token(merchant.id, merchant.role)

    assert auth_client.get(
        "/test/platform-admin",
        headers={"Authorization": f"Bearer {admin_token}"},
    ).status_code == 200
    assert auth_client.get(
        "/test/platform-admin",
        headers={"Authorization": f"Bearer {merchant_token}"},
    ).status_code == 403
    assert auth_client.get(
        "/test/merchant",
        headers={"Authorization": f"Bearer {merchant_token}"},
    ).status_code == 200
    assert auth_client.get(
        "/test/merchant",
        headers={"Authorization": f"Bearer {admin_token}"},
    ).status_code == 403


def test_merchant_cannot_access_another_merchants_record(auth_client, db_session):
    first_merchant = Merchant(name="First Shop")
    second_merchant = Merchant(name="Second Shop")
    db_session.add_all([first_merchant, second_merchant])
    db_session.flush()
    user = User(
        merchant_id=first_merchant.id,
        email="first@example.com",
        password_hash=get_password_hash("correct-password"),
        role="merchant",
    )
    db_session.add(user)
    first_order = Order(
        merchant_id=first_merchant.id,
        external_order_number="FIRST-ORDER",
        customer_name="First Customer",
        customer_email="first-customer@example.com",
        order_date=datetime.now(timezone.utc),
        total_amount=Decimal("10.00"),
        currency="EUR",
        status="processing",
    )
    second_order = Order(
        merchant_id=second_merchant.id,
        external_order_number="SECOND-ORDER",
        customer_name="Second Customer",
        customer_email="second-customer@example.com",
        order_date=datetime.now(timezone.utc),
        total_amount=Decimal("20.00"),
        currency="EUR",
        status="processing",
    )
    db_session.add_all([first_order, second_order])
    db_session.commit()

    token = create_access_token(user.id, user.role)
    headers = {"Authorization": f"Bearer {token}"}

    own_order_response = auth_client.get(
        f"/test/orders/{first_order.id}", headers=headers
    )
    other_order_response = auth_client.get(
        f"/test/orders/{second_order.id}", headers=headers
    )

    assert own_order_response.status_code == 200
    assert other_order_response.status_code == 404


def test_main_app_registers_login_and_allows_frontend_preflight():
    from app.main import app

    with TestClient(app) as client:
        response = client.options(
            "/api/v1/auth/login",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "POST" in response.headers["access-control-allow-methods"]
