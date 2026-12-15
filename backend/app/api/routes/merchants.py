"""Platform Admin endpoints for merchant account management."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_platform_admin
from app.db.session import get_db
from app.models import Merchant
from app.schemas.merchant import MerchantCreate, MerchantResponse, MerchantUpdate


router = APIRouter(
    tags=["merchants"],
    dependencies=[Depends(require_platform_admin)],
)


@router.get("", response_model=list[MerchantResponse])
def list_merchants(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Merchant]:
    """Return a page of merchant accounts for platform administrators."""
    return (
        db.query(Merchant)
        .order_by(Merchant.created_at.desc(), Merchant.id)
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.post("", response_model=MerchantResponse, status_code=status.HTTP_201_CREATED)
def create_merchant(
    merchant_data: MerchantCreate,
    db: Session = Depends(get_db),
) -> Merchant:
    """Create an active merchant account."""
    merchant = Merchant(name=merchant_data.name)
    db.add(merchant)
    db.commit()
    db.refresh(merchant)
    return merchant


@router.get("/{merchant_id}", response_model=MerchantResponse)
def get_merchant(merchant_id: UUID, db: Session = Depends(get_db)) -> Merchant:
    """Return one merchant account or 404 when it does not exist."""
    merchant = db.get(Merchant, merchant_id)
    if merchant is None:
        raise HTTPException(status_code=404, detail="Merchant not found.")
    return merchant


@router.patch("/{merchant_id}", response_model=MerchantResponse)
def update_merchant(
    merchant_id: UUID,
    merchant_data: MerchantUpdate,
    db: Session = Depends(get_db),
) -> Merchant:
    """Update a merchant name or its platform access status."""
    merchant = db.get(Merchant, merchant_id)
    if merchant is None:
        raise HTTPException(status_code=404, detail="Merchant not found.")

    for field, value in merchant_data.model_dump(exclude_unset=True).items():
        setattr(merchant, field, value)

    db.commit()
    db.refresh(merchant)
    return merchant
