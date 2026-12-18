"""Notification fake for testing."""

from dataclasses import dataclass, field
from typing import Any, List
from laravelpy_notifications.notification import Notification


@dataclass
class SentNotification:
    """Record of a sent notification for testing."""
    notification: Notification
    channel: str
    envelope: Any | None = None


class NotificationFake:
    """Fake notification channel for testing."""

    def __init__(self):
        self.sent: List[SentNotification] = []

    def record_sent(self, notification: Notification, channel: str, envelope: Any | None = None) -> None:
        """Record a sent notification."""
        self.sent.append(SentNotification(notification=notification, channel=channel, envelope=envelope))

    def assert_sent(self, count: int | None = None, callback: Any | None = None) -> None:
        """Assert that notifications were sent."""
        if count is not None:
            assert len(self.sent) == count, f"Expected {count} sent notifications, got {len(self.sent)}"

        if callback:
            matches = [e for e in self.sent if callback(e)]
            assert len(matches) > 0, "No notifications matched the callback"

    def assert_not_sent(self, callback: Any | None = None) -> None:
        """Assert that no notifications were sent matching callback."""
        if callback:
            matches = [e for e in self.sent if callback(e)]
            assert len(matches) == 0, f"Expected no matching notifications, got {len(matches)}"
        else:
            assert len(self.sent) == 0, f"Expected no sent notifications, got {len(self.sent)}"

    def reset(self) -> None:
        """Reset the fake."""
        self.sent.clear()


# Global fake instance
_notification_fake: NotificationFake | None = None


def get_notification_fake() -> NotificationFake:
    """Get the global notification fake instance."""
    global _notification_fake
    if _notification_fake is None:
        _notification_fake = NotificationFake()
    return _notification_fake


def reset_notification_fake() -> None:
    """Reset the global notification fake."""
    global _notification_fake
    if _notification_fake:
        _notification_fake.reset()