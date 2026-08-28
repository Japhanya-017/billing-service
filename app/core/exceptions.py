from fastapi import Request
from fastapi.responses import JSONResponse


class BillingException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 400,
    ):
        self.message = message
        self.status_code = status_code


class InvoiceNotFoundException(BillingException):
    def __init__(self):
        super().__init__(
            message="The requested invoice could not be found.",
            status_code=404,
        )


class PaymentNotFoundException(BillingException):
    def __init__(self):
        super().__init__(
            message="The requested payment could not be found.",
            status_code=404,
        )


class InvalidPaymentException(BillingException):
    def __init__(self, message: str):
        super().__init__(
            message=message,
            status_code=400,
        )


class InvoiceServiceUnavailableException(BillingException):
    def __init__(self):
        super().__init__(
            message="Invoice service is currently unavailable. Please try again later.",
            status_code=503,
        )


async def billing_exception_handler(
    request: Request,
    exc: BillingException,
):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
        },
    )