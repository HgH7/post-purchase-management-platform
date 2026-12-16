"""Response schemas for merchant dashboard and analytics reports."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class SummaryResponse(BaseModel):
    total_orders: int
    pending_returns: int
    total_refunds: int
    open_support_tickets: int


class StatusCount(BaseModel):
    status: str
    count: int


class CurrencyTotal(BaseModel):
    currency: str
    total: Decimal


class OrderReportResponse(BaseModel):
    date_from: date | None
    date_to: date | None
    total_orders: int
    sales_by_currency: list[CurrencyTotal]
    by_status: list[StatusCount]


class ReturnReasonCount(BaseModel):
    reason: str
    count: int


class ReturnReportResponse(BaseModel):
    date_from: date | None
    date_to: date | None
    total_returns: int
    by_status: list[StatusCount]
    by_reason: list[ReturnReasonCount]


class RefundReportResponse(BaseModel):
    date_from: date | None
    date_to: date | None
    total_refunds: int
    amount_by_currency: list[CurrencyTotal]
    by_status: list[StatusCount]
