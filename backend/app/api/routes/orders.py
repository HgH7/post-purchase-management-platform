"""Merchant-only endpoints for creating and managing orders."""

from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import require_merchant
from app.db.session import get_db
from app.models import Order, User
from app.schemas.orders import OrderCreate, OrderListResponse, OrderResponse, OrderStatus, OrderUpdate


router = APIRouter(tags=["orders"])


def get_order_for_merchant(db: Session, order_id: UUID, merchant_id: UUID) -> Order:
    """Look up an order inside the authenticated merchant's data only."""
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.merchant_id == merchant_id)
        .first()
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order


def commit_order(db: Session, order: Order) -> Order:
    """Save an order and turn the merchant-scoped unique conflict into 409."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An order with this number already exists for your merchant.",
        )
    db.refresh(order)
    return order


@router.get("", response_model=OrderListResponse)
def list_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    order_status: OrderStatus | None = Query(default=None, alias="status"),
    date_from: date | None = None,
    date_to: date | None = None,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> OrderListResponse:
    """Return one page of the signed-in merchant's matching orders."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from must be on or before date_to.",
        )

    query = db.query(Order).filter(Order.merchant_id == current_user.merchant_id)
    if order_status:
        query = query.filter(Order.status == order_status)
    if date_from:
        start = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        query = query.filter(Order.order_date >= start)
    if date_to:
        end_exclusive = datetime.combine(
            date_to + timedelta(days=1), time.min, tzinfo=timezone.utc
        )
        query = query.filter(Order.order_date < end_exclusive)

    total = query.count()
    items = (
        query.order_by(Order.order_date.desc(), Order.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return OrderListResponse(items=items, page=page, page_size=page_size, total=total)


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Order:
    """Create an order for the signed-in merchant."""
    order = Order(
        merchant_id=current_user.merchant_id,
        **order_data.model_dump(),
    )
    db.add(order)
    return commit_order(db, order)


@router.get("/{order_id}", response_model=OrderResponse)
def read_order(
    order_id: UUID,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Order:
    """Return an order only when it belongs to the signed-in merchant."""
    return get_order_for_merchant(db, order_id, current_user.merchant_id)


@router.patch("/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: UUID,
    order_data: OrderUpdate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Order:
    """Update permitted order fields without changing its merchant owner."""
    order = get_order_for_merchant(db, order_id, current_user.merchant_id)
    for field_name, value in order_data.model_dump(exclude_unset=True).items():
        setattr(order, field_name, value)
    return commit_order(db, order)
