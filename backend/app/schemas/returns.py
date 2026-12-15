"""Request and response fields for returns and exchanges."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AliasPath, BaseModel, ConfigDict, Field, StringConstraints


RequestType = Literal["return", "exchange"]
RequestStatus = Literal["requested", "approved", "rejected", "completed"]


class ReturnCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: UUID
    request_type: RequestType
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ReturnUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: RequestStatus


class ReturnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    merchant_id: UUID
    order_id: UUID
    order_number: str = Field(validation_alias=AliasPath("order", "external_order_number"))
    request_type: RequestType
    reason: str
    status: str
    requested_at: datetime
    updated_at: datetime


class ReturnListResponse(BaseModel):
    items: list[ReturnResponse]
    page: int
    page_size: int
    total: int
