from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.logging_config import get_logger
from app.core.security import get_current_user

from app.schemas.payment import (
    PaymentCreate,
    PaymentResponse,
    PaymentSummary,
)

from app.services.payment_service import PaymentService


router = APIRouter(
    prefix="/billing",
    tags=["Billing"],
)

logger = get_logger(__name__)


# =========================================================
# GET BILLING RECORDS
# =========================================================

@router.get("/")
async def get_billing_records(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):

    logger.info(
        "GET /billing | user=%s",
        current_user.get("sub"),
    )

    service = PaymentService(db)

    return await service.get_billing_records()


# =========================================================
# GET GLOBAL BILLING SUMMARY
# =========================================================

@router.get("/summary")
async def get_billing_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):

    logger.info(
        "GET /billing/summary | user=%s",
        current_user.get("sub"),
    )

    service = PaymentService(db)

    return await service.get_billing_summary()


# =========================================================
# GET INVOICE BILLING DETAILS
# =========================================================

@router.get(
    "/invoice/{invoice_id}",
    response_model=PaymentSummary,
)
async def get_billing_details(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):

    logger.info(
        "GET /billing/invoice/%s | user=%s",
        invoice_id,
        current_user.get("sub"),
    )

    service = PaymentService(db)

    return await service.get_invoice_summary(
        invoice_id,
    )


# =========================================================
# GET PAYMENT HISTORY
# =========================================================

@router.get(
    "/invoice/{invoice_id}/payments",
    response_model=list[PaymentResponse],
)
async def get_invoice_payments(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):

    logger.info(
        "GET /billing/invoice/%s/payments | user=%s",
        invoice_id,
        current_user.get("sub"),
    )

    service = PaymentService(db)

    return service.get_invoice_payments(
        invoice_id
    )


# =========================================================
# CREATE PAYMENT
# =========================================================

@router.post(
    "/payments",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_payment(
    payment_data: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):

    logger.info(
        "POST /billing/payments | user=%s | invoice_id=%s",
        current_user.get("sub"),
        payment_data.invoice_id,
    )

    service = PaymentService(db)

    payment = await service.create_payment(
        payment_data,
    )

    logger.info(
        "POST /billing/payments completed | payment_id=%s",
        payment.id,
    )

    return payment


# =========================================================
# GET SINGLE PAYMENT
# =========================================================

@router.get(
    "/payments/{payment_id}",
    response_model=PaymentResponse,
)
async def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):

    logger.info(
        "GET /billing/payments/%s | user=%s",
        payment_id,
        current_user.get("sub"),
    )

    service = PaymentService(db)

    return service.get_payment(
        payment_id
    )
