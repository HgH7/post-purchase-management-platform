from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Merchant, Order, SupportTicket, User


TICKETS_URL = "/api/v1/support/tickets"
ASSIGNEES_URL = "/api/v1/support/assignees"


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
    token = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


def add_user(db, email, merchant=None):
    user = User(
        email=email,
        password_hash="unused-test-hash",
        role="merchant" if merchant else "platform_admin",
        merchant=merchant,
    )
    db.add(user)
    db.commit()
    return user


def add_order(db, merchant):
    order = Order(
        merchant=merchant,
        external_order_number=f"{merchant.name}-001",
        customer_name="Taylor Customer",
        customer_email="taylor@example.com",
        order_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
        total_amount=Decimal("25.00"),
        currency="USD",
        status="delivered",
    )
    db.add(order)
    db.commit()
    return order


def ticket_data(**changes):
    return {
        "customer_name": "Taylor Customer",
        "customer_email": "taylor@example.com",
        "subject": "Missing item",
        "description": "One item was missing from the package.\nThe package was intact.",
        **changes,
    }


def create_ticket(client, headers, **changes):
    response = client.post(TICKETS_URL, headers=headers, json=ticket_data(**changes))
    assert response.status_code == 201
    return response.json()


def test_create_and_view_ticket_with_customer_order_and_assignee(client, db_session):
    shop = Merchant(name="shop")
    owner = add_user(db_session, "owner@shop.example.com", shop)
    assignee = add_user(db_session, "support@shop.example.com", shop)
    order = add_order(db_session, shop)
    data = ticket_data(order_id=str(order.id), assigned_to_user_id=str(assignee.id))
    ticket = create_ticket(client, auth_headers(owner), **data)

    assert {field: ticket[field] for field in data} == data
    assert ticket["merchant_id"] == str(shop.id)
    assert ticket["order_number"] == order.external_order_number
    assert ticket["assigned_to_email"] == assignee.email
    assert ticket["status"] == "open"
    assert ticket["created_at"] and ticket["updated_at"]

    response = client.get(f"{TICKETS_URL}/{ticket['id']}", headers=auth_headers(assignee))
    assert response.status_code == 200
    assert response.json() == ticket

    stored = db_session.get(SupportTicket, UUID(ticket["id"]))
    assert stored.merchant_id == shop.id
    assert stored.order_id == order.id
    assert stored.assigned_to_user_id == assignee.id
    assert stored.customer_name == data["customer_name"]
    assert stored.customer_email == data["customer_email"]
    assert stored.subject == data["subject"]
    assert stored.description == data["description"]


def test_update_status_reassign_and_clear_optional_links(client, db_session):
    shop = Merchant(name="shop")
    owner = add_user(db_session, "owner@shop.example.com", shop)
    first = add_user(db_session, "first@shop.example.com", shop)
    second = add_user(db_session, "second@shop.example.com", shop)
    order = add_order(db_session, shop)
    headers = auth_headers(owner)
    ticket = create_ticket(client, headers)
    assert ticket["order_id"] is None and ticket["assigned_to_user_id"] is None
    path = f"{TICKETS_URL}/{ticket['id']}"

    assigned = client.patch(
        path,
        headers=headers,
        json={"status": "in_progress", "order_id": str(order.id), "assigned_to_user_id": str(first.id)},
    )
    assert assigned.status_code == 200
    assert assigned.json()["assigned_to_email"] == first.email
    assert assigned.json()["order_number"] == order.external_order_number
    assert assigned.json()["status"] == "in_progress"

    reassigned = client.patch(path, headers=headers, json={"assigned_to_user_id": str(second.id)})
    assert reassigned.status_code == 200
    assert reassigned.json()["assigned_to_email"] == second.email
    assert reassigned.json()["status"] == "in_progress"
    assert reassigned.json()["order_id"] == str(order.id)

    cleared = client.patch(
        path, headers=headers, json={"status": "resolved", "assigned_to_user_id": None, "order_id": None}
    )
    assert cleared.status_code == 200
    assert cleared.json()["status"] == "resolved"
    assert cleared.json()["created_at"] == ticket["created_at"]
    assert cleared.json()["order_number"] is None
    assert cleared.json()["assigned_to_email"] is None
    stored = db_session.get(SupportTicket, UUID(ticket["id"]))
    assert stored.status == "resolved"
    assert stored.order_id is None and stored.assigned_to_user_id is None


def test_status_filter_and_pagination_are_merchant_scoped(client, db_session):
    owner = add_user(db_session, "owner@example.com", Merchant(name="shop"))
    other = add_user(db_session, "other@example.com", Merchant(name="other"))
    headers = auth_headers(owner)
    own_tickets = [create_ticket(client, headers) for _ in range(3)]
    for ticket in own_tickets[:2]:
        path = f"{TICKETS_URL}/{ticket['id']}"
        assert client.patch(path, headers=headers, json={"status": "closed"}).status_code == 200
    foreign_ticket = create_ticket(client, auth_headers(other))
    foreign_path = f"{TICKETS_URL}/{foreign_ticket['id']}"
    assert client.patch(foreign_path, headers=auth_headers(other), json={"status": "closed"}).status_code == 200

    unfiltered = client.get(TICKETS_URL, headers=headers)
    assert unfiltered.json()["total"] == 3
    assert {item["id"] for item in unfiltered.json()["items"]} == {ticket["id"] for ticket in own_tickets}

    ids = set()
    for page in (1, 2):
        response = client.get(
            TICKETS_URL, headers=headers, params={"status": "closed", "page": page, "page_size": 1}
        )
        assert response.status_code == 200
        result = response.json()
        assert result["total"] == 2 and result["page"] == page
        assert len(result["items"]) == 1
        ids.add(result["items"][0]["id"])
    assert ids == {ticket["id"] for ticket in own_tickets[:2]}
    assert client.get(foreign_path, headers=headers).status_code == 404
    assert client.patch(foreign_path, headers=headers, json={"status": "open"}).status_code == 404


def test_rejects_unknown_and_cross_merchant_links_on_create_and_update(client, db_session):
    shop = Merchant(name="shop")
    owner = add_user(db_session, "owner@example.com", shop)
    teammate = add_user(db_session, "teammate@example.com", shop)
    other = add_user(db_session, "other@example.com", Merchant(name="other"))
    admin = add_user(db_session, "admin@example.com")
    foreign_order = add_order(db_session, other.merchant)
    headers = auth_headers(owner)
    ticket = create_ticket(client, headers)
    path = f"{TICKETS_URL}/{ticket['id']}"

    for changes in (
        {"order_id": str(foreign_order.id)},
        {"order_id": str(uuid4())},
        {"assigned_to_user_id": str(other.id)},
        {"assigned_to_user_id": str(admin.id)},
        {"assigned_to_user_id": str(uuid4())},
    ):
        response = client.post(TICKETS_URL, headers=headers, json=ticket_data(**changes))
        assert response.status_code == 404
        response = client.patch(path, headers=headers, json={"status": "closed", **changes})
        assert response.status_code == 404

    bad_assignment = client.patch(
        path, headers=headers, json={"order_id": str(foreign_order.id), "assigned_to_user_id": str(teammate.id)}
    )
    assert bad_assignment.status_code == 404
    assert client.get(path, headers=headers).json() == ticket
    assert db_session.query(SupportTicket).count() == 1


def test_inconsistent_existing_links_do_not_expose_another_merchants_data(client, db_session):
    shop = Merchant(name="shop")
    owner = add_user(db_session, "owner@example.com", shop)
    other = add_user(db_session, "other@example.com", Merchant(name="other"))
    foreign_order = add_order(db_session, other.merchant)
    rows = [
        SupportTicket(merchant_id=shop.id, status="open", order_id=foreign_order.id, **ticket_data()),
        SupportTicket(merchant_id=shop.id, status="open", assigned_to_user_id=other.id, **ticket_data()),
    ]
    db_session.add_all(rows)
    db_session.commit()
    headers = auth_headers(owner)

    assert client.get(TICKETS_URL, headers=headers).json()["total"] == 0
    for row in rows:
        assert client.get(f"{TICKETS_URL}/{row.id}", headers=headers).status_code == 404


def test_validates_ticket_fields_and_filter(client, db_session):
    owner = add_user(db_session, "owner@example.com", Merchant(name="shop"))
    headers = auth_headers(owner)
    for changes in (
        {"customer_name": " "},
        {"customer_email": "invalid-email"},
        {"subject": "x" * 201},
        {"description": "\x00"},
        {"merchant_id": str(uuid4())},
        {"status": "closed"},
        {"order_id": "not-a-uuid"},
    ):
        response = client.post(TICKETS_URL, headers=headers, json=ticket_data(**changes))
        assert response.status_code == 422, response.json()
    assert db_session.query(SupportTicket).count() == 0

    ticket = create_ticket(client, headers)
    path = f"{TICKETS_URL}/{ticket['id']}"
    for changes in ({}, {"status": None}, {"status": "unknown"}, {"merchant_id": str(uuid4())}):
        assert client.patch(path, headers=headers, json=changes).status_code == 422
    assert client.get(path, headers=headers).json() == ticket
    assert client.get(TICKETS_URL, headers=headers, params={"status": "unknown"}).status_code == 422


def test_assignee_picker_only_lists_merchant_users_and_safe_fields(client, db_session):
    shop = Merchant(name="shop")
    owner = add_user(db_session, "a-owner@example.com", shop)
    teammate = add_user(db_session, "b-teammate@example.com", shop)
    add_user(db_session, "c-other@example.com", Merchant(name="other"))
    add_user(db_session, "d-admin@example.com")

    response = client.get(
        ASSIGNEES_URL, headers=auth_headers(owner), params={"page": 2, "page_size": 1}
    )
    assert response.status_code == 200
    assert response.json() == {
        "items": [{"id": str(teammate.id), "email": teammate.email}],
        "page": 2,
        "page_size": 1,
        "total": 2,
    }


def test_support_requires_active_merchant_authentication(client, db_session):
    owner = add_user(db_session, "owner@example.com", Merchant(name="shop"))
    admin = add_user(db_session, "admin@example.com")

    for path in (TICKETS_URL, ASSIGNEES_URL):
        assert client.get(path).status_code == 401
        assert client.get(path, headers=auth_headers(admin)).status_code == 403

    owner.merchant.is_active = False
    db_session.commit()
    assert client.post(TICKETS_URL, headers=auth_headers(owner), json=ticket_data()).status_code == 401
