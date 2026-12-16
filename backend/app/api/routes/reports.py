"""Merchant-scoped dashboard summary and analytics endpoints."""

from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.dependencies import require_merchant
from app.db.session import get_db
from app.models import Order, Refund, Return, SupportTicket, User
from app.schemas.reports import (
    CurrencyTotal,
    OrderReportResponse,
    RefundReportResponse,
    ReturnReasonCount,
    ReturnReportResponse,
    StatusCount,
    SummaryResponse,
)


router = APIRouter(tags=["reports"])


def validate_date_range(date_from: date | None, date_to: date | None) -> None:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="date_from must be on or before date_to.",
        )


def date_filtered(query, column, date_from: date | None, date_to: date | None):
    """Apply an inclusive UTC calendar date range to a timestamp query."""
    if date_from:
        query = query.filter(column >= datetime.combine(date_from, time.min, tzinfo=timezone.utc))
    if date_to:
        end_exclusive = datetime.combine(
            date_to + timedelta(days=1), time.min, tzinfo=timezone.utc
        )
        query = query.filter(column < end_exclusive)
    return query


def status_counts(db: Session, model, merchant_id, date_from, date_to, timestamp_column):
    query = db.query(model.status, func.count(model.id)).filter(model.merchant_id == merchant_id)
    if timestamp_column is not None:
        query = date_filtered(query, timestamp_column, date_from, date_to)
    return [StatusCount(status=key, count=count) for key, count in query.group_by(model.status).order_by(model.status).all()]


@router.get("/summary", response_model=SummaryResponse)
def read_summary(
    date_from: date | None = None,
    date_to: date | None = None,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> SummaryResponse:
    """Return operational counts for the authenticated merchant."""
    validate_date_range(date_from, date_to)
    merchant_id = current_user.merchant_id

    orders = date_filtered(
        db.query(Order).filter(Order.merchant_id == merchant_id),
        Order.order_date, date_from, date_to,
    )
    returns = date_filtered(
        db.query(Return).filter(Return.merchant_id == merchant_id),
        Return.requested_at, date_from, date_to,
    )
    refunds = date_filtered(
        db.query(Refund).filter(Refund.merchant_id == merchant_id),
        Refund.requested_at, date_from, date_to,
    )
    tickets = date_filtered(
        db.query(SupportTicket).filter(SupportTicket.merchant_id == merchant_id),
        SupportTicket.created_at, date_from, date_to,
    )
    return SummaryResponse(
        total_orders=orders.with_entities(func.count(Order.id)).scalar() or 0,
        pending_returns=returns.filter(Return.status == "requested").with_entities(func.count(Return.id)).scalar() or 0,
        total_refunds=refunds.with_entities(func.count(Refund.id)).scalar() or 0,
        open_support_tickets=tickets.filter(SupportTicket.status == "open").with_entities(func.count(SupportTicket.id)).scalar() or 0,
    )


@router.get("/orders", response_model=OrderReportResponse)
def read_order_report(
    date_from: date | None = None,
    date_to: date | None = None,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> OrderReportResponse:
    validate_date_range(date_from, date_to)
    query = date_filtered(
        db.query(Order).filter(Order.merchant_id == current_user.merchant_id),
        Order.order_date, date_from, date_to,
    )
    total = query.with_entities(func.count(Order.id)).scalar() or 0
    sales = query.with_entities(Order.currency, func.sum(Order.total_amount)).group_by(Order.currency).order_by(Order.currency).all()
    return OrderReportResponse(
        date_from=date_from,
        date_to=date_to,
        total_orders=total,
        sales_by_currency=[CurrencyTotal(currency=currency.strip(), total=amount) for currency, amount in sales],
        by_status=status_counts(db, Order, current_user.merchant_id, date_from, date_to, Order.order_date),
    )


@router.get("/returns", response_model=ReturnReportResponse)
def read_return_report(
    date_from: date | None = None,
    date_to: date | None = None,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> ReturnReportResponse:
    validate_date_range(date_from, date_to)
    query = date_filtered(
        db.query(Return).filter(Return.merchant_id == current_user.merchant_id),
        Return.requested_at, date_from, date_to,
    )
    total = query.with_entities(func.count(Return.id)).scalar() or 0
    by_status = status_counts(db, Return, current_user.merchant_id, date_from, date_to, Return.requested_at)
    reasons_query = db.query(Return.reason, func.count(Return.id)).filter(
        Return.merchant_id == current_user.merchant_id
    )
    reasons_query = date_filtered(reasons_query, Return.requested_at, date_from, date_to)
    by_reason = [
        ReturnReasonCount(reason=reason, count=count)
        for reason, count in reasons_query.group_by(Return.reason).order_by(func.count(Return.id).desc(), Return.reason).all()
    ]
    return ReturnReportResponse(
        date_from=date_from, date_to=date_to, total_returns=total,
        by_status=by_status, by_reason=by_reason,
    )


@router.get("/refunds", response_model=RefundReportResponse)
def read_refund_report(
    date_from: date | None = None,
    date_to: date | None = None,
    current_user: User = Depends(require_merchant),
    db: Session = Depends(get_db),
) -> RefundReportResponse:
    validate_date_range(date_from, date_to)
    query = date_filtered(
        db.query(Refund).filter(Refund.merchant_id == current_user.merchant_id),
        Refund.requested_at, date_from, date_to,
    )
    total = query.with_entities(func.count(Refund.id)).scalar() or 0
    amounts = query.with_entities(Refund.currency, func.sum(Refund.amount)).group_by(Refund.currency).order_by(Refund.currency).all()
    return RefundReportResponse(
        date_from=date_from, date_to=date_to,
        total_refunds=total,
        amount_by_currency=[CurrencyTotal(currency=currency.strip(), total=amount) for currency, amount in amounts],
        by_status=status_counts(db, Refund, current_user.merchant_id, date_from, date_to, Refund.requested_at),
    )
