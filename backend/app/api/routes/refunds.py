"""Merchant-only endpoints for managing refund decisions."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.api.dependencies import require_merchant
from app.db.session import get_db
from app.models import Order, Refund, Return, User
from app.schemas.refunds import (
    RefundCreate,
    RefundListResponse,
    RefundResponse,
    RefundStatus,
    RefundUpdate,
)
from app.services.orders import get_order_for_merchant


router = APIRouter(tags=["refunds"])


def refunds_for_merchant(db: Session, merchant_id: UUID):
    """Limit refunds to records whose merchant and order both match the user."""
    return (
        db.query(Refund)
        .join(Order, Refund.order_id == Order.id)
        .outerjoin(Return, Refund.return_id == Return.id)
        .filter(
            Refund.merchant_id == merchant_id,
            Order.merchant_id == merchant_id,
            or_(
                Refund.return_id.is_(None),
                and_(Return.merchant_id == merchant_id, Return.order_id == Order.id),
            ),
        )
    )


def get_refund_for_merchant(db: Session, refund_id: UUID, merchant_id: UUID) -> Refund:
    """Return one refund only when its linked records remain merchant-owned."""
    refund = refunds_for_merchant(db, merchant_id).filter(Refund.id == refund_id).first()
    if refund is None:
        raise HTTPException(status_code=404, detail="Refund not found.")
    return refund


@router.get("", response_model=RefundListResponse)
def list_refunds(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    refund_status: RefundStatus | None = Query(default=None, alias="status"),
    order_id: UUID | None = None,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> RefundListResponse:
    """Return one page of the authenticated merchant's refunds."""
    query = refunds_for_merchant(db, current_user.merchant_id)
    if refund_status is not None:
        query = query.filter(Refund.status == refund_status)
    if order_id is not None:
        query = query.filter(Refund.order_id == order_id)

    total = query.count()
    items = (
        query.order_by(Refund.requested_at.desc(), Refund.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return RefundListResponse(items=items, page=page, page_size=page_size, total=total)


@router.post("", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
def create_refund(
    refund_data: RefundCreate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Refund:
    """Record a refund request without sending or transferring money."""
    order = get_order_for_merchant(db, refund_data.order_id, current_user.merchant_id)
    if refund_data.currency != order.currency:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Refund currency must match the order currency.",
        )

    return_request = None
    if refund_data.return_id is not None:
        return_request = (
            db.query(Return)
            .filter(
                Return.id == refund_data.return_id,
                Return.merchant_id == current_user.merchant_id,
                Return.order_id == order.id,
            )
            .first()
        )
        if return_request is None:
            raise HTTPException(status_code=404, detail="Return request not found.")

    refund = Refund(
        merchant_id=current_user.merchant_id,
        order=order,
        return_request=return_request,
        amount=refund_data.amount,
        currency=refund_data.currency,
        status="requested",
    )
    db.add(refund)
    db.commit()
    db.refresh(refund)
    return refund


@router.get("/{refund_id}", response_model=RefundResponse)
def read_refund(
    refund_id: UUID,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Refund:
    """Return one refund owned by the signed-in merchant."""
    return get_refund_for_merchant(db, refund_id, current_user.merchant_id)


@router.patch("/{refund_id}", response_model=RefundResponse)
def update_refund(
    refund_id: UUID,
    refund_data: RefundUpdate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Refund:
    """Update a refund decision status for the signed-in merchant."""
    refund = get_refund_for_merchant(db, refund_id, current_user.merchant_id)
    refund.status = refund_data.status
    db.commit()
    db.refresh(refund)
    return refund
