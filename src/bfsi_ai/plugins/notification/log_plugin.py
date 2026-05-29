from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from bfsi_ai.plugins.base import NotificationPlugin
from bfsi_ai.plugins.registry import register_plugin


class LogNotificationPlugin(NotificationPlugin):
    """Writes notifications to stderr as JSON lines. Useful for demos and
    deterministic tests."""

    name = "log"

    def send(self, *, subject: str, body: str, recipient: str | None = None, **meta) -> bool:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "subject": subject,
            "recipient": recipient,
            "body": body,
            **meta,
        }
        sys.stderr.write(json.dumps(record, default=str) + "\n")
        return True


register_plugin("notification", "log", LogNotificationPlugin)
