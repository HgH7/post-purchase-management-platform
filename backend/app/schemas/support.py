"""Request and response schemas for merchant support tickets."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AliasPath,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)


TicketStatus = Literal["open", "in_progress", "resolved", "closed"]
ShortText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]+$"),
]
Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]+$"),
]


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_name: ShortText
    customer_email: EmailStr = Field(max_length=254)
    subject: ShortText
    description: Description
    order_id: UUID | None = None
    assigned_to_user_id: UUID | None = None


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: TicketStatus | None = None
    order_id: UUID | None = None
    assigned_to_user_id: UUID | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> "TicketUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("Status cannot be null.")
        return self


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    merchant_id: UUID
    order_id: UUID | None
    order_number: str | None = Field(
        default=None, validation_alias=AliasPath("order", "external_order_number")
    )
    assigned_to_user_id: UUID | None
    assigned_to_email: str | None = Field(
        default=None, validation_alias=AliasPath("assigned_to", "email")
    )
    customer_name: str
    customer_email: str
    subject: str
    description: str
    status: str
    created_at: datetime
    updated_at: datetime


class TicketListResponse(BaseModel):
    items: list[TicketResponse]
    page: int
    page_size: int
    total: int


class AssigneeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str


class AssigneeListResponse(BaseModel):
    items: list[AssigneeResponse]
    page: int
    page_size: int
    total: int
