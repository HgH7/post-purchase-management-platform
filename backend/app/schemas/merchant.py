"""Request and response validation for merchant administration."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MerchantCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class MerchantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    is_active: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def require_at_least_one_change(self) -> "MerchantUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide a name or account status to update.")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Name cannot be empty.")
        if "is_active" in self.model_fields_set and self.is_active is None:
            raise ValueError("Account status must be true or false.")
        return self


class MerchantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
