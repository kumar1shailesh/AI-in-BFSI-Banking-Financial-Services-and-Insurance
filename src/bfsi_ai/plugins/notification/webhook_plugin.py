from __future__ import annotations

from bfsi_ai.config import settings
from bfsi_ai.plugins.base import NotificationPlugin
from bfsi_ai.plugins.registry import register_plugin


class WebhookNotificationPlugin(NotificationPlugin):
    name = "webhook"

    def __init__(self) -> None:
        self.url = settings.webhook_url

    def send(self, *, subject: str, body: str, recipient: str | None = None, **meta) -> bool:
        if not self.url:
            return False
        import httpx  # lazy

        try:
            r = httpx.post(
                self.url,
                json={"subject": subject, "body": body, "recipient": recipient, **meta},
                timeout=10.0,
            )
            return r.is_success
        except Exception:
            return False


register_plugin("notification", "webhook", WebhookNotificationPlugin)
