"""Request and response validation for refund records."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AliasPath, BaseModel, ConfigDict, Field, StringConstraints, field_validator


RefundStatus = Literal["requested", "approved", "rejected", "recorded"]
RefundAmount = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
CurrencyCode = Annotated[
    str,
    StringConstraints(min_length=3, max_length=3, pattern="^[A-Z]{3}$"),
]


class RefundCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: UUID
    return_id: UUID | None = None
    amount: RefundAmount
    currency: CurrencyCode

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value


class RefundUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: RefundStatus


class RefundResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    merchant_id: UUID
    order_id: UUID
    order_number: str = Field(validation_alias=AliasPath("order", "external_order_number"))
    return_id: UUID | None
    amount: Decimal
    currency: str
    status: RefundStatus
    requested_at: datetime
    updated_at: datetime


class RefundListResponse(BaseModel):
    items: list[RefundResponse]
    page: int
    page_size: int
    total: int
