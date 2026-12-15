"""Request and response fields for merchant order management."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


OrderStatus = Literal["pending", "processing", "shipped", "delivered", "cancelled"]
OrderAmount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_order_number: str = Field(min_length=1, max_length=100)
    customer_name: str = Field(min_length=1, max_length=200)
    customer_email: EmailStr
    order_date: datetime
    total_amount: OrderAmount
    currency: str = Field(min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    status: OrderStatus = "pending"
    tracking_number: str | None = Field(default=None, max_length=120)

    @field_validator("external_order_number", "customer_name")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("order_date")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Order date must include a timezone.")
        return value


class OrderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_order_number: str | None = Field(default=None, min_length=1, max_length=100)
    customer_name: str | None = Field(default=None, min_length=1, max_length=200)
    customer_email: EmailStr | None = None
    order_date: datetime | None = None
    total_amount: OrderAmount | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    status: OrderStatus | None = None
    tracking_number: str | None = Field(default=None, max_length=120)

    @field_validator("external_order_number", "customer_name")
    @classmethod
    def trim_required_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("order_date")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Order date must include a timezone.")
        return value

    @model_validator(mode="after")
    def require_at_least_one_change(self) -> "OrderUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")
        required_fields = {
            "external_order_number",
            "customer_name",
            "customer_email",
            "order_date",
            "total_amount",
            "currency",
            "status",
        }
        for field_name in self.model_fields_set & required_fields:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null.")
        return self


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    merchant_id: UUID
    external_order_number: str
    customer_name: str
    customer_email: EmailStr
    order_date: datetime
    total_amount: Decimal
    currency: str
    status: OrderStatus
    tracking_number: str | None
    created_at: datetime
    updated_at: datetime


class OrderListResponse(BaseModel):
    items: list[OrderResponse]
    page: int
    page_size: int
    total: int
