"""Notification manager for handling notification channels."""

from typing import Any
from dataclasses import dataclass, field
import logging

from laravelpy_core import Container
from laravelpy_notifications.channels import (
    ChannelInterface,
    MailChannel,
    DatabaseChannel,
    BroadcastChannel,
)
from laravelpy_notifications.notification import Notification
from laravelpy_notifications.fake import NotificationFake

logger = logging.getLogger(__name__)


@dataclass
class NotificationConfig:
    """Notification configuration."""
    default: str = "database"
    driver: str | None = None


class NotificationManager:
    """Manages notification channels and sending notifications."""

    def __init__(self, container: Container | None = None, config: NotificationConfig | None = None):
        self.container = container
        self.config = config or NotificationConfig()
        self._channels: dict[str, ChannelInterface] = {}
        self._resolved: dict[str, ChannelInterface] = {}
        self._fake: NotificationFake | None = None

    def channel(self, name: str | None = None) -> ChannelInterface:
        """Get a notification channel by name."""
        name = name or self.config.default
        if name not in self._resolved:
            self._resolved[name] = self._create_channel(name)
        return self._resolved[name]

    def _create_channel(self, name: str) -> ChannelInterface:
        """Create a channel instance."""
        config = self.config.__dict__.copy()

        if name == "mail":
            return MailChannel()
        elif name == "database":
            return DatabaseChannel()
        elif name == "broadcast":
            return BroadcastChannel()
        else:
            raise ValueError(f"Unknown notification channel: {name}")

    def send(self, notification: Notification, channel: str | None = None) -> bool:
        """Send a notification via a channel."""
        envelope = notification.to_channel(channel or self.config.default)
        return self.channel(channel or self.config.default).send(envelope)

    def fake(self) -> NotificationFake:
        """Get a fake notification channel for testing."""
        from laravelpy_notifications.fake import NotificationFake
        self._fake = NotificationFake()
        return self._fake

    def assert_sent(self, count: int | None = None, callback: Any | None = None) -> None:
        """Assert that notifications were sent."""
        fake = self._fake
        if not fake:
            raise AssertionError("Notification fake not enabled. Call NotificationManager.fake() first.")

        sent = fake.sent
        if count is not None:
            assert len(sent) == count, f"Expected {count} sent notifications, got {len(sent)}"

        if callback:
            matches = [e for e in sent if callback(e)]
            assert len(matches) > 0, "No notifications matched the callback"

    def assert_not_sent(self, callback: Any | None = None) -> None:
        """Assert that no notifications were sent matching callback."""
        fake = self._fake
        if not fake:
            raise AssertionError("Notification fake not enabled. Call NotificationManager.fake() first.")

        sent = fake.sent
        if callback:
            matches = [e for e in sent if callback(e)]
            assert len(matches) == 0, f"Expected no matching notifications, got {len(matches)}"
        else:
            assert len(sent) == 0, f"Expected no sent notifications, got {len(sent)}"

    def reset(self) -> None:
        """Reset the fake notification channel."""
        if self._fake:
            self._fake.reset()


def create_notification_manager(
    container: Container | None = None,
    config: NotificationConfig | None = None,
) -> NotificationManager:
    """Factory function to create a NotificationManager."""
    return NotificationManager(container, config)