"""Merchant-only endpoints for customer support tickets and assignees."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session, contains_eager

from app.api.dependencies import require_merchant
from app.db.session import get_db
from app.models import Order, SupportTicket, User
from app.schemas.support import (
    AssigneeListResponse,
    TicketCreate,
    TicketListResponse,
    TicketResponse,
    TicketStatus,
    TicketUpdate,
)
from app.services.orders import get_order_for_merchant


router = APIRouter(tags=["support"])


def merchant_users(db: Session, merchant_id: UUID):
    return db.query(User).filter(User.merchant_id == merchant_id, User.role == "merchant")


def get_assignee(db: Session, user_id: UUID, merchant_id: UUID) -> User:
    assignee = merchant_users(db, merchant_id).filter(User.id == user_id).first()
    if assignee is None:
        raise HTTPException(status_code=404, detail="Assignee not found.")
    return assignee


def merchant_tickets(db: Session, merchant_id: UUID):
    return (
        db.query(SupportTicket)
        .outerjoin(SupportTicket.order)
        .outerjoin(SupportTicket.assigned_to)
        .options(
            contains_eager(SupportTicket.order), contains_eager(SupportTicket.assigned_to)
        )
        .filter(
            SupportTicket.merchant_id == merchant_id,
            or_(SupportTicket.order_id.is_(None), Order.merchant_id == merchant_id),
            or_(
                SupportTicket.assigned_to_user_id.is_(None),
                and_(User.merchant_id == merchant_id, User.role == "merchant"),
            ),
        )
    )


def get_ticket(db: Session, ticket_id: UUID, merchant_id: UUID) -> SupportTicket:
    ticket = merchant_tickets(db, merchant_id).filter(SupportTicket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    return ticket


@router.get("/assignees", response_model=AssigneeListResponse)
def list_assignees(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> AssigneeListResponse:
    query = merchant_users(db, current_user.merchant_id)
    total = query.count()
    items = (
        query.order_by(User.email, User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return AssigneeListResponse(items=items, page=page, page_size=page_size, total=total)


@router.get("/tickets", response_model=TicketListResponse)
def list_tickets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ticket_status: TicketStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> TicketListResponse:
    query = merchant_tickets(db, current_user.merchant_id)
    if ticket_status is not None:
        query = query.filter(SupportTicket.status == ticket_status)

    total = query.count()
    items = (
        query.order_by(SupportTicket.created_at.desc(), SupportTicket.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return TicketListResponse(items=items, page=page, page_size=page_size, total=total)


@router.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    data: TicketCreate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> SupportTicket:
    merchant_id = current_user.merchant_id
    order = get_order_for_merchant(db, data.order_id, merchant_id) if data.order_id else None
    assignee = (
        get_assignee(db, data.assigned_to_user_id, merchant_id)
        if data.assigned_to_user_id else None
    )
    ticket = SupportTicket(
        merchant_id=merchant_id,
        order=order,
        assigned_to=assignee,
        status="open",
        **data.model_dump(exclude={"order_id", "assigned_to_user_id"}),
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
def read_ticket(
    ticket_id: UUID,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> SupportTicket:
    return get_ticket(db, ticket_id, current_user.merchant_id)


@router.patch("/tickets/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: UUID,
    data: TicketUpdate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> SupportTicket:
    merchant_id = current_user.merchant_id
    ticket = get_ticket(db, ticket_id, merchant_id)
    changes = data.model_dump(exclude_unset=True, exclude={"order_id", "assigned_to_user_id"})
    if "order_id" in data.model_fields_set:
        changes["order"] = (
            get_order_for_merchant(db, data.order_id, merchant_id) if data.order_id else None
        )
    if "assigned_to_user_id" in data.model_fields_set:
        changes["assigned_to"] = (
            get_assignee(db, data.assigned_to_user_id, merchant_id)
            if data.assigned_to_user_id else None
        )
    for field_name, value in changes.items():
        setattr(ticket, field_name, value)

    db.commit()
    db.refresh(ticket)
    return ticket
