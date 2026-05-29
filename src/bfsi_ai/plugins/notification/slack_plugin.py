from __future__ import annotations

from bfsi_ai.config import settings
from bfsi_ai.plugins.base import NotificationPlugin
from bfsi_ai.plugins.registry import register_plugin


class SlackNotificationPlugin(NotificationPlugin):
    name = "slack"

    def __init__(self) -> None:
        self.url = settings.slack_webhook_url

    def send(self, *, subject: str, body: str, recipient: str | None = None, **meta) -> bool:
        if not self.url:
            return False
        import httpx

        text = f"*{subject}*\n{body}"
        if recipient:
            text += f"\n_recipient: {recipient}_"
        try:
            r = httpx.post(self.url, json={"text": text}, timeout=10.0)
            return r.is_success
        except Exception:
            return False


register_plugin("notification", "slack", SlackNotificationPlugin)
