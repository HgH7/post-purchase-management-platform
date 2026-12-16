"""Merchant-only endpoints for return and exchange requests."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, contains_eager

from app.api.dependencies import require_merchant
from app.db.session import get_db
from app.models import Order, Return, User
from app.schemas.returns import RequestStatus, ReturnCreate, ReturnListResponse, ReturnResponse, ReturnUpdate
from app.services.orders import get_order_for_merchant


router = APIRouter(tags=["returns"])


def merchant_returns(db: Session, merchant_id: UUID):
    return (
        db.query(Return)
        .join(Return.order)
        .options(contains_eager(Return.order))
        .filter(Return.merchant_id == merchant_id, Order.merchant_id == merchant_id)
    )


def get_return_for_merchant(db: Session, return_id: UUID, merchant_id: UUID) -> Return:
    request = merchant_returns(db, merchant_id).filter(Return.id == return_id).first()
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found.")
    return request


@router.get("", response_model=ReturnListResponse)
def list_returns(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    request_status: RequestStatus | None = Query(default=None, alias="status"),
    order_id: UUID | None = None,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> ReturnListResponse:
    query = merchant_returns(db, current_user.merchant_id)
    if request_status is not None:
        query = query.filter(Return.status == request_status)
    if order_id is not None:
        query = query.filter(Return.order_id == order_id)

    total = query.count()
    items = (
        query.order_by(Return.requested_at.desc(), Return.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ReturnListResponse(items=items, page=page, page_size=page_size, total=total)


@router.post("", response_model=ReturnResponse, status_code=status.HTTP_201_CREATED)
def create_return(
    request_data: ReturnCreate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Return:
    order = get_order_for_merchant(db, request_data.order_id, current_user.merchant_id)
    request = Return(
        merchant_id=current_user.merchant_id,
        order=order,
        request_type=request_data.request_type,
        reason=request_data.reason,
        status="requested",
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


@router.get("/{return_id}", response_model=ReturnResponse)
def read_return(
    return_id: UUID,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Return:
    return get_return_for_merchant(db, return_id, current_user.merchant_id)


@router.patch("/{return_id}", response_model=ReturnResponse)
def update_return(
    return_id: UUID,
    request_data: ReturnUpdate,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> Return:
    request = get_return_for_merchant(db, return_id, current_user.merchant_id)
    request.status = request_data.status
    db.commit()
    db.refresh(request)
    return request
