from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Order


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
