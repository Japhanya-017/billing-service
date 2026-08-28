import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.routes.payment import router as payment_router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.exceptions import (
    BillingException,
    billing_exception_handler,
)
from app.core.logging_config import (
    get_logger,
    setup_logging,
)
from app.models import Payment
from app.routes import payment


setup_logging()

logger = get_logger(__name__)


Base.metadata.create_all(
    bind=engine
)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)


app.add_exception_handler(
    BillingException,
    billing_exception_handler,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    logger.warning(
        "Validation error | method=%s | path=%s",
        request.method,
        request.url.path,
    )

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Please check the information you entered and try again.",
        },
    )


@app.middleware("http")
async def request_logging_middleware(
    request: Request,
    call_next,
):
    request_id = str(uuid.uuid4())

    start_time = time.perf_counter()

    logger.info(
        "REQUEST START | request_id=%s | method=%s | path=%s",
        request_id,
        request.method,
        request.url.path,
    )

    try:

        response = await call_next(request)

    except Exception:

        duration = (
            time.perf_counter() - start_time
        )

        logger.exception(
            "REQUEST FAILED | request_id=%s | method=%s | "
            "path=%s | duration=%.3fs",
            request_id,
            request.method,
            request.url.path,
            duration,
        )

        raise

    duration = (
        time.perf_counter() - start_time
    )

    logger.info(
        "REQUEST END | request_id=%s | method=%s | "
        "path=%s | status=%s | duration=%.3fs",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration,
    )

    response.headers["X-Request-ID"] = request_id

    return response


@app.get(
    "/",
    tags=["Health"],
)
async def root():
    logger.info(
        "Health endpoint accessed"
    )

    return {
        "success": True,
        "message": "Billing service is running.",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


@app.get(
    "/health",
    tags=["Health"],
)
async def health_check():
    logger.info(
        "Health check requested"
    )

    return {
        "success": True,
        "message": "Billing service is healthy.",
    }


app.include_router(
    payment.router,
)