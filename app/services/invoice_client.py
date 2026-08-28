import httpx

from app.core.config import settings
from app.core.exceptions import (
    InvoiceNotFoundException,
    InvoiceServiceUnavailableException,
)
from app.core.logging_config import get_logger


logger = get_logger(__name__)


class InvoiceClient:

   
    async def get_invoice(
        self,
        invoice_id: int,
        token: str | None = None,
    ) -> dict:

        url = (
            f"{settings.INVOICE_SERVICE_URL}"
            f"/api/v1/invoices/{invoice_id}"
        )

        headers = {}

        if token:
            headers["Authorization"] = f"Bearer {token}"

        logger.info(
            "Requesting invoice details | invoice_id=%s",
            invoice_id,
        )

        try:

            async with httpx.AsyncClient(
                timeout=10.0
            ) as client:

                response = await client.get(
                    url,
                    headers=headers,
                )

        except httpx.RequestError:

            logger.exception(
                "Invoice service unavailable | invoice_id=%s",
                invoice_id,
            )

            raise InvoiceServiceUnavailableException()

        if response.status_code == 404:

            logger.warning(
                "Invoice not found | invoice_id=%s",
                invoice_id,
            )

            raise InvoiceNotFoundException()

        if response.status_code >= 500:

            logger.error(
                "Invoice service server error | invoice_id=%s | status=%s",
                invoice_id,
                response.status_code,
            )

            raise InvoiceServiceUnavailableException()

        if response.status_code >= 400:

            logger.warning(
                "Invoice request rejected | invoice_id=%s | status=%s",
                invoice_id,
                response.status_code,
            )

            raise InvoiceNotFoundException()

        return response.json()


    async def get_invoices(
        self,
        token: str | None = None,
    ) -> list[dict]:

        url = (
            f"{settings.INVOICE_SERVICE_URL}"
            f"/invoices"
        )

        headers = {}

        if token:
            headers["Authorization"] = f"Bearer {token}"

        logger.info("Invoice request | url=%s | has_auth=%s",url,
            bool(headers.get("Authorization")),
)
        logger.info(
            "Requesting invoice list from invoice service"
        )

        try:

            async with httpx.AsyncClient(
                timeout=10.0
            ) as client:

                response = await client.get(
                    url,
                    headers=headers,
                )

        except httpx.RequestError:

            logger.exception(
                "Invoice service unavailable while fetching invoices"
            )

            raise InvoiceServiceUnavailableException()

        if response.status_code >= 500:

            logger.error(
                "Invoice service returned server error | status=%s",
                response.status_code,
            )

            raise InvoiceServiceUnavailableException()

        if response.status_code >= 400:

            logger.error(
                "Unable to fetch invoices | status=%s",
                response.status_code,
            )

            raise InvoiceServiceUnavailableException()

        data = response.json()

        if isinstance(data, list):
            return data

        if isinstance(data, dict):

            if isinstance(
                data.get("data"),
                list,
            ):
                return data["data"]

            if isinstance(
                data.get("items"),
                list,
            ):
                return data["items"]

        logger.warning(
            "Invoice service returned unexpected invoice list format"
        )

        return []


   
    async def update_invoice_status(
        self,
        invoice_id: int,
        status: str,
        token: str | None = None,
    ) -> None:

        url = (
            f"{settings.INVOICE_SERVICE_URL}"
            f"/api/v1/invoices/{invoice_id}/status"
        )

        headers = {}

        if token:
            headers["Authorization"] = f"Bearer {token}"

        logger.info(
            "Updating invoice status | invoice_id=%s | status=%s",
            invoice_id,
            status,
        )

        try:

            async with httpx.AsyncClient(
                timeout=10.0
            ) as client:

                response = await client.patch(
                    url,
                    json={
                        "status": status,
                    },
                    headers=headers,
                )

        except httpx.RequestError:

            logger.exception(
                "Unable to update invoice status | invoice_id=%s",
                invoice_id,
            )

            raise InvoiceServiceUnavailableException()

        if response.status_code >= 400:

            logger.error(
                "Invoice status update failed | invoice_id=%s | status=%s",
                invoice_id,
                response.status_code,
            )

            raise InvoiceServiceUnavailableException()