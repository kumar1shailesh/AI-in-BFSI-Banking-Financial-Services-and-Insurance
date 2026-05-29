"""Demonstrates how to add a custom plugin at runtime.

Pretend we want a new notification channel that just collects messages in a
list (handy in tests). We define it, register it, and the orchestrator can
already pick it up via `configs/default.yaml::plugins.notification`.
"""
from __future__ import annotations

from bfsi_ai.plugins import NotificationPlugin, register_plugin


class InMemoryNotification(NotificationPlugin):
    name = "in_memory"
    SENT: list[dict] = []

    def send(self, *, subject: str, body: str, recipient: str | None = None, **meta) -> bool:
        self.SENT.append({"subject": subject, "body": body, "recipient": recipient, **meta})
        return True


register_plugin("notification", "in_memory", InMemoryNotification)


if __name__ == "__main__":
    from bfsi_ai.plugins import get_plugin, list_plugins

    print("notification plugins:", list_plugins("notification"))
    plugin = get_plugin("notification", "in_memory")
    plugin.send(subject="demo", body="hello world", recipient="ops@example.com")
    print("captured:", InMemoryNotification.SENT)
