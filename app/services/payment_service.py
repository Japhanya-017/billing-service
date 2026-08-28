from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    InvalidPaymentException,
    PaymentNotFoundException,
)
from app.core.logging_config import get_logger
from app.models.payment import Payment
from app.schemas.payment import (
    OutstandingInvoiceResponse,
    PaymentCreate,
    PaymentSummary,
)
from app.services.invoice_client import InvoiceClient


logger = get_logger(__name__)


class PaymentService:

    def __init__(
        self,
        db: Session,
    ):
        self.db = db
        self.invoice_client = InvoiceClient()

    async def create_payment(
        self,
        payment_data: PaymentCreate,
    ) -> Payment:

        logger.info(
            "Creating payment | invoice_id=%s | amount=%s",
            payment_data.invoice_id,
            payment_data.amount,
        )

        invoice = await self.invoice_client.get_invoice(
            payment_data.invoice_id,
        )

        invoice_total = Decimal(
            str(
                invoice.get(
                    "total",
                    0,
                )
            )
        )

        invoice_number = invoice.get(
            "invoice_number"
        )

        if invoice_total <= 0:

            logger.warning(
                "Invalid invoice total | invoice_id=%s",
                payment_data.invoice_id,
            )

            raise InvalidPaymentException(
                "This invoice does not have a valid total amount."
            )

        # -----------------------------------------------------
        # EXISTING PAYMENTS
        # -----------------------------------------------------

        existing_paid = self._get_total_paid(
            payment_data.invoice_id
        )

        outstanding = (
            invoice_total -
            existing_paid
        )

        if outstanding <= 0:

            logger.warning(
                "Invoice already paid | invoice_id=%s",
                payment_data.invoice_id,
            )

            raise InvalidPaymentException(
                "This invoice has already been fully paid."
            )

        if payment_data.amount <= 0:

            raise InvalidPaymentException(
                "Payment amount must be greater than zero."
            )

        if payment_data.amount > outstanding:

            raise InvalidPaymentException(
                "The payment amount cannot exceed the "
                "outstanding invoice amount."
            )

        if payment_data.transaction_reference:

            existing_reference = self.db.scalar(
                select(Payment).where(
                    Payment.transaction_reference
                    ==
                    payment_data.transaction_reference
                )
            )

            if existing_reference:

                logger.warning(
                    "Duplicate transaction reference | reference=%s",
                    payment_data.transaction_reference,
                )

                raise InvalidPaymentException(
                    "This transaction reference has already been recorded."
                )

        payment = Payment(
            invoice_id=payment_data.invoice_id,
            invoice_number=invoice_number,
            amount=payment_data.amount,
            payment_date=payment_data.payment_date,
            payment_method=payment_data.payment_method.upper(),
            transaction_reference=(
                payment_data.transaction_reference
            ),
            status="SUCCESS",
            notes=payment_data.notes,
        )

        self.db.add(payment)

        self.db.commit()

        self.db.refresh(payment)

        # -----------------------------------------------------
        # CALCULATE NEW BALANCE
        # -----------------------------------------------------

        new_total_paid = (
            existing_paid +
            payment_data.amount
        )

        new_outstanding = (
            invoice_total -
            new_total_paid
        )

        if new_outstanding <= 0:

            new_invoice_status = "PAID"

        else:

            new_invoice_status = "PARTIALLY_PAID"

        try:

            await self.invoice_client.update_invoice_status(
                payment_data.invoice_id,
                new_invoice_status,
            )

        except Exception:

            self.db.delete(payment)

            self.db.commit()

            logger.exception(
                "Payment rollback because invoice status update failed | "
                "invoice_id=%s",
                payment_data.invoice_id,
            )

            raise InvalidPaymentException(
                "Payment could not be completed because "
                "the invoice status could not be updated."
            )

        logger.info(
            "Payment created successfully | payment_id=%s | "
            "invoice_id=%s | amount=%s | invoice_status=%s",
            payment.id,
            payment.invoice_id,
            payment.amount,
            new_invoice_status,
        )

        return payment

    def get_payment(
        self,
        payment_id: int,
    ) -> Payment:

        logger.info(
            "Fetching payment | payment_id=%s",
            payment_id,
        )

        payment = self.db.get(
            Payment,
            payment_id,
        )

        if not payment:

            logger.warning(
                "Payment not found | payment_id=%s",
                payment_id,
            )

            raise PaymentNotFoundException()

        return payment

    def get_invoice_payments(
        self,
        invoice_id: int,
    ) -> list[Payment]:

        logger.info(
            "Fetching payment history | invoice_id=%s",
            invoice_id,
        )

        payments = self.db.scalars(
            select(Payment)
            .where(
                Payment.invoice_id == invoice_id,
                Payment.status == "SUCCESS",
            )
            .order_by(
                Payment.payment_date.desc(),
                Payment.id.desc(),
            )
        ).all()

        return list(payments)

    def _get_total_paid(
        self,
        invoice_id: int,
    ) -> Decimal:

        result = self.db.scalar(
            select(
                func.coalesce(
                    func.sum(
                        Payment.amount
                    ),
                    0,
                )
            )
            .where(
                Payment.invoice_id == invoice_id,
                Payment.status == "SUCCESS",
            )
        )

        return Decimal(
            str(
                result or 0
            )
        )

    async def get_invoice_summary(
        self,
        invoice_id: int,
    ) -> PaymentSummary:

        logger.info(
            "Generating invoice billing summary | invoice_id=%s",
            invoice_id,
        )

        invoice = await self.invoice_client.get_invoice(
            invoice_id,
        )

        invoice_total = Decimal(
            str(
                invoice.get(
                    "total",
                    0,
                )
            )
        )

        total_paid = self._get_total_paid(
            invoice_id
        )

        outstanding = max(
            invoice_total -
            total_paid,
            Decimal("0.00"),
        )

        invoice_status = invoice.get(
            "status",
            "UNKNOWN",
        )

        return PaymentSummary(
            invoice_id=invoice_id,
            invoice_number=invoice.get(
                "invoice_number"
            ),
            invoice_total=invoice_total,
            total_paid=total_paid,
            outstanding_amount=outstanding,
            invoice_status=invoice_status,
        )

    async def get_billing_records(
        self,
    ) -> list[dict]:

        logger.info(
            "Fetching billing records"
        )

        invoices = await self.invoice_client.get_invoices()

        billing_records = []

        for invoice in invoices:

            invoice_id = invoice.get(
                "id"
            )

            if not invoice_id:
                continue

            invoice_total = Decimal(
                str(
                    invoice.get(
                        "total",
                        0,
                    )
                )
            )

            total_paid = self._get_total_paid(
                invoice_id
            )

            outstanding = max(
                invoice_total -
                total_paid,
                Decimal("0.00"),
            )

            invoice_status = invoice.get(
                "status"
            )

            if outstanding == 0:

                billing_status = "PAID"

            elif total_paid > 0:

                billing_status = "PARTIALLY_PAID"

            else:

                billing_status = invoice_status or "UNPAID"

            billing_records.append(
                {
                    "invoice_id": invoice_id,
                    "invoice_number": invoice.get(
                        "invoice_number"
                    ),
                    "client_id": invoice.get(
                        "client_id"
                    ),
                    "client_name": invoice.get(
                        "client_name"
                    ),
                    "invoice_date": invoice.get(
                        "invoice_date"
                    ),
                    "due_date": invoice.get(
                        "due_date"
                    ),
                    "invoice_total": invoice_total,
                    "total_paid": total_paid,
                    "outstanding_amount": outstanding,
                    "status": billing_status,
                }
            )

        logger.info(
            "Billing records generated | count=%s",
            len(billing_records),
        )

        return billing_records

    async def get_billing_summary(
        self,
    ) -> dict:

        logger.info(
            "Generating global billing summary"
        )

        invoices = await self.invoice_client.get_invoices()

        total_invoiced = Decimal("0.00")
        total_paid = Decimal("0.00")
        outstanding = Decimal("0.00")

        paid_invoice_count = 0
        partially_paid_count = 0
        unpaid_invoice_count = 0

        payment_count = self.db.scalar(
            select(
                func.count(Payment.id)
            )
            .where(
                Payment.status == "SUCCESS"
            )
        ) or 0

        for invoice in invoices:

            invoice_id = invoice.get(
                "id"
            )

            if not invoice_id:
                continue

            invoice_total = Decimal(
                str(
                    invoice.get(
                        "total",
                        0,
                    )
                )
            )

            invoice_paid = self._get_total_paid(
                invoice_id
            )

            invoice_outstanding = max(
                invoice_total -
                invoice_paid,
                Decimal("0.00"),
            )

            total_invoiced += invoice_total
            total_paid += invoice_paid
            outstanding += invoice_outstanding

            if invoice_outstanding == 0:

                paid_invoice_count += 1

            elif invoice_paid > 0:

                partially_paid_count += 1

            else:

                unpaid_invoice_count += 1

        return {
            "total_invoiced": total_invoiced,
            "total_paid": total_paid,
            "outstanding_amount": outstanding,
            "payment_count": payment_count,
            "paid_invoice_count": paid_invoice_count,
            "partially_paid_invoice_count": (
                partially_paid_count
            ),
            "unpaid_invoice_count": (
                unpaid_invoice_count
            ),
        }

    async def get_outstanding_invoices(
        self,
    ) -> list[OutstandingInvoiceResponse]:

        logger.info(
            "Fetching outstanding invoices"
        )

        invoices = await self.invoice_client.get_invoices()

        outstanding_invoices = []

        for invoice in invoices:

            invoice_id = invoice.get(
                "id"
            )

            if not invoice_id:
                continue

            invoice_total = Decimal(
                str(
                    invoice.get(
                        "total",
                        0,
                    )
                )
            )

            total_paid = self._get_total_paid(
                invoice_id
            )

            outstanding = max(
                invoice_total -
                total_paid,
                Decimal("0.00"),
            )

            if outstanding <= 0:
                continue

            outstanding_invoices.append(
                OutstandingInvoiceResponse(
                    invoice_id=invoice_id,
                    invoice_number=invoice.get(
                        "invoice_number"
                    ),
                    invoice_total=invoice_total,
                    total_paid=total_paid,
                    outstanding_amount=outstanding,
                )
            )

        return outstanding_invoices
