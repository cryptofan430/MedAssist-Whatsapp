import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class WhatsAppClient:
    def __init__(self) -> None:
        self.base_url = f"https://graph.facebook.com/{settings.whatsapp_api_version}"
        self.headers = {
            "Authorization": f"Bearer {settings.whatsapp_access_token}",
            "Content-Type": "application/json",
        }

    @property
    def configured(self) -> bool:
        return bool(settings.whatsapp_access_token and settings.whatsapp_phone_number_id)

    async def send_text(self, to_phone: str, body: str) -> dict:
        if not self.configured:
            logger.warning("WhatsApp not configured — message not sent to %s", to_phone)
            return {"ok": False, "error": "not_configured"}

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_phone.lstrip("+"),
            "type": "text",
            "text": {"preview_url": False, "body": body},
        }
        url = f"{self.base_url}/{settings.whatsapp_phone_number_id}/messages"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=self.headers, json=payload)
            if response.status_code >= 400:
                logger.error("WhatsApp send failed: %s %s", response.status_code, response.text)
                return {"ok": False, "error": response.text, "status_code": response.status_code}
            return {"ok": True, "data": response.json()}

    async def mark_as_read(self, message_id: str) -> None:
        if not self.configured:
            return
        url = f"{self.base_url}/{settings.whatsapp_phone_number_id}/messages"
        payload = {"messaging_product": "whatsapp", "status": "read", "message_id": message_id}
        async with httpx.AsyncClient(timeout=15.0) as client:
            await client.post(url, headers=self.headers, json=payload)


whatsapp_client = WhatsAppClient()
