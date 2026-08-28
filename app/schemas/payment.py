from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    invoice_id: int = Field(
        gt=0,
        description="Invoice ID",
    )

    amount: Decimal = Field(
        gt=0,
        decimal_places=2,
        max_digits=12,
    )

    payment_date: date

    payment_method: str = Field(
        min_length=2,
        max_length=30,
    )

    transaction_reference: str | None = Field(
        default=None,
        max_length=100,
    )

    notes: str | None = Field(
        default=None,
        max_length=1000,
    )


class PaymentResponse(BaseModel):
    id: int
    invoice_id: int
    invoice_number: str
    amount: Decimal
    payment_date: date
    payment_method: str
    transaction_reference: str | None
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


class PaymentSummary(BaseModel):
    invoice_id: int
    invoice_number: str
    invoice_total: Decimal
    total_paid: Decimal
    outstanding_amount: Decimal
    invoice_status: str


class OutstandingInvoiceResponse(BaseModel):
    invoice_id: int
    invoice_number: str
    invoice_total: Decimal
    total_paid: Decimal
    outstanding_amount: Decimal
    due_date: date
    invoice_status: str