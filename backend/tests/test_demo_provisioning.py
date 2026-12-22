import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.db.session import get_db
from app.main import app
from app.models import Merchant, User
from scripts.provision_demo_account import (
    DEMO_EMAIL,
    DEMO_MERCHANT_ID,
    DEMO_MERCHANT_NAME,
    ProvisioningError,
    provision_demo_account,
)


def unexpected_password_prompt():
    pytest.fail("Existing records should be checked before prompting for a password.")


def test_provisioned_user_can_sign_in_and_repeat_is_read_only(db_session, monkeypatch):
    password = "local-only demo test password"
    with db_session.begin():
        assert provision_demo_account(db_session, lambda: password) is True

    with db_session.begin():
        user = db_session.scalars(select(User)).one()
        merchant = db_session.scalars(select(Merchant)).one()
        original_hash = user.password_hash
        assert original_hash != password
        assert verify_password(password, original_hash)
        assert user.merchant_id == merchant.id == DEMO_MERCHANT_ID
        assert merchant.name == DEMO_MERCHANT_NAME
        assert merchant.is_active is True
        assert provision_demo_account(db_session, unexpected_password_prompt) is False

    with db_session.begin():
        assert db_session.scalar(select(func.count()).select_from(Merchant)) == 1
        assert db_session.scalars(select(User)).one().password_hash == original_hash

    monkeypatch.setenv("JWT_SECRET_KEY", "local-only-test-signing-key-for-demo-provisioning")

    def use_test_database():
        with Session(db_session.get_bind()) as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, use_test_database)
    with TestClient(app) as client:
        login = client.post("/api/v1/auth/login", data={"username": DEMO_EMAIL, "password": password})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        profile = client.get("/api/v1/auth/me", headers=headers)
        assert profile.status_code == 200
        assert profile.json()["email"] == DEMO_EMAIL
        assert profile.json()["role"] == "merchant"
        assert profile.json()["merchant_id"] == str(DEMO_MERCHANT_ID)
        summary = client.get("/api/v1/reports/summary", headers=headers)
        assert summary.status_code == 200
        assert summary.json()["total_orders"] == 0


def test_case_insensitive_email_collision_leaves_existing_user_alone(db_session):
    existing = User(email=DEMO_EMAIL.upper(), role="platform_admin", password_hash="existing")
    with db_session.begin():
        db_session.add(existing)

    with pytest.raises(ProvisioningError, match="conflict"), db_session.begin():
        provision_demo_account(db_session, unexpected_password_prompt)

    assert db_session.scalars(select(Merchant)).all() == []
    user = db_session.scalars(select(User)).one()
    assert user.id == existing.id
    assert user.role == "platform_admin"
    assert user.password_hash == "existing"


def test_inactive_demo_merchant_is_never_reactivated(db_session):
    with db_session.begin():
        db_session.add(Merchant(id=DEMO_MERCHANT_ID, name=DEMO_MERCHANT_NAME, is_active=False))

    with pytest.raises(ProvisioningError, match="inactive"), db_session.begin():
        provision_demo_account(db_session, unexpected_password_prompt)

    assert db_session.get(Merchant, DEMO_MERCHANT_ID).is_active is False
    assert db_session.scalars(select(User)).all() == []


def test_short_password_creates_neither_record(db_session):
    with pytest.raises(ProvisioningError, match="16 characters"), db_session.begin():
        provision_demo_account(db_session, lambda: "short")

    assert db_session.scalars(select(Merchant)).all() == []
    assert db_session.scalars(select(User)).all() == []
