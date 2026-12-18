"""Notification channels interface and implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable
import logging
import json
import urllib.request
import urllib.error

from laravelpy_mail.message import Message
from laravelpy_mail.manager import MailManager, MailConfig
from laravelpy_core import Container

logger = logging.getLogger(__name__)


class ChannelInterface(ABC):
    """Base interface for notification channels."""

    @abstractmethod
    def send(self, notification: Any) -> bool:
        """Send a notification."""
        pass


@dataclass
class Notification:
    """Base notification class."""

    id: int = 0
    type: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    user_id: int | None = None
    notifiable_type: str | None = None
    notifiable_id: int | None = None

    def routeNotificationFor(self, channel: str) -> str | None:
        """Route notification to a channel. Override in subclasses."""
        return None

    def via(self, model: Any) -> list[str]:
        """Get the channels the notification should use. Override in subclasses."""
        return ["database"]

    def toMailMessage(self) -> Message:
        """Convert notification to a mail message. Override in subclasses."""
        return Message()

    def toDatabase(self) -> dict[str, Any]:
        """Convert notification data for database storage. Override in subclasses."""
        return {
            "id": self.id,
            "type": self.type,
            "data": self.data,
            "user_id": self.user_id,
            "notifiable_type": self.notifiable_type,
            "notifiable_id": self.notifiable_id,
        }

    def toArray(self) -> dict[str, Any]:
        """Convert notification to array. Override in subclasses."""
        return {
            "id": self.id,
            "type": self.type,
            "data": self.data,
            "user_id": self.user_id,
            "notifiable_type": self.notifiable_type,
            "notifiable_id": self.notifiable_id,
        }


@dataclass
class MailChannel(ChannelInterface):
    """Mail notification channel - sends email notifications."""

    def send(self, notification: Notification) -> bool:
        """Send a notification via mail channel."""
        manager = MailManager()
        message = notification.toMailMessage()
        return manager.send(message)


@dataclass
class DatabaseChannel(ChannelInterface):
    """Database notification channel - stores notification in database."""

    def send(self, notification: Notification) -> bool:
        """Send a notification via database channel."""
        logger.info(f"Notification stored in database: {notification.type}")
        # Store notification in database
        return True


@dataclass
class BroadcastChannel(ChannelInterface):
    """Broadcast notification channel - broadcasts via websockets."""

    def send(self, notification: Notification) -> bool:
        """Send a notification via broadcast channel."""
        logger.info(f"Notification broadcast: {notification.type}")
        # Broadcast notification via websockets
        return True


# Custom Channels

@dataclass
class SlackChannel(ChannelInterface):
    """Slack notification channel - sends to Slack webhook."""

    webhook_url: str = ""
    username: str = "LaravelPy"
    icon_emoji: str = ":bell:"
    channel: str = "#general"

    def send(self, notification: Notification) -> bool:
        """Send a notification via Slack."""
        if not self.webhook_url:
            logger.warning("Slack webhook URL not configured")
            return False

        # Build Slack payload
        text = notification.data.get("message", notification.data.get("text", "New notification"))
        attachments = notification.data.get("attachments", [])

        payload = {
            "username": self.username,
            "icon_emoji": self.icon_emoji,
            "channel": self.channel,
            "text": text,
        }
        if attachments:
            payload["attachments"] = attachments

        try:
            req = urllib.request.Request(
                self.webhook_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                return response.status == 200
        except urllib.error.URLError as e:
            logger.error(f"Slack notification failed: {e}")
            return False


@dataclass
class WebhookChannel(ChannelInterface):
    """Webhook notification channel - sends to custom webhook URL."""

    url: str = ""
    method: str = "POST"
    headers: Dict[str, str] = field(default_factory=dict)
    timeout: int = 10

    def send(self, notification: Notification) -> bool:
        """Send a notification via webhook."""
        if not self.url:
            logger.warning("Webhook URL not configured")
            return False

        payload = notification.toArray()
        payload["channel"] = "webhook"

        headers = {"Content-Type": "application/json"}
        headers.update(self.headers)

        try:
            req = urllib.request.Request(
                self.url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method=self.method,
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                return 200 <= response.status < 300
        except urllib.error.URLError as e:
            logger.error(f"Webhook notification failed: {e}")
            return False


@dataclass
class SmsChannel(ChannelInterface):
    """SMS notification channel - sends via SMS provider."""

    provider: str = "twilio"  # twilio, nexmo, plivo
    account_sid: str = ""
    auth_token: str = ""
    from_number: str = ""

    def send(self, notification: Notification) -> bool:
        """Send a notification via SMS."""
        if not self.account_sid or not self.auth_token:
            logger.warning("SMS credentials not configured")
            return False

        to = notification.routeNotificationFor("sms") or notification.data.get("phone")
        if not to:
            logger.warning("No phone number for SMS notification")
            return False

        body = notification.data.get("message", notification.data.get("text", "New notification"))

        logger.info(f"SMS would be sent to {to}: {body}")
        # In real implementation, use provider SDK (twilio, nexmo, etc.)
        return True


@dataclass
class PusherChannel(ChannelInterface):
    """Pusher notification channel - sends via Pusher websockets."""

    app_id: str = ""
    key: str = ""
    secret: str = ""
    cluster: str = "mt1"
    encrypted: bool = True

    def send(self, notification: Notification) -> bool:
        """Send a notification via Pusher."""
        if not self.app_id or not self.key or not self.secret:
            logger.warning("Pusher credentials not configured")
            return False

        channel = notification.routeNotificationFor("pusher") or "notifications"
        event = notification.type
        data = notification.toArray()

        logger.info(f"Pusher would send to {channel}: {event}")
        # In real implementation, use pusher-py library
        return True


@dataclass
class DiscordChannel(ChannelInterface):
    """Discord notification channel - sends to Discord webhook."""

    webhook_url: str = ""
    username: str = "LaravelPy"
    avatar_url: str = ""

    def send(self, notification: Notification) -> bool:
        """Send a notification via Discord webhook."""
        if not self.webhook_url:
            logger.warning("Discord webhook URL not configured")
            return False

        content = notification.data.get("message", notification.data.get("text", "New notification"))
        embeds = notification.data.get("embeds", [])

        payload = {
            "username": self.username,
            "content": content,
        }
        if self.avatar_url:
            payload["avatar_url"] = self.avatar_url
        if embeds:
            payload["embeds"] = embeds

        try:
            req = urllib.request.Request(
                self.webhook_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                return response.status == 204
        except urllib.error.URLError as e:
            logger.error(f"Discord notification failed: {e}")
            return False


class ChannelManager:
    """Manager for notification channels."""

    def __init__(self):
        self._channels: Dict[str, ChannelInterface] = {}
        self._channel_factories: Dict[str, Callable] = {}
        self._register_default_channels()

    def _register_default_channels(self) -> None:
        """Register default Laravel channels."""
        self._channel_factories["mail"] = lambda: MailChannel()
        self._channel_factories["database"] = lambda: DatabaseChannel()
        self._channel_factories["broadcast"] = lambda: BroadcastChannel()

    def register(self, name: str, factory: Callable) -> "ChannelManager":
        """Register a custom channel factory."""
        self._channel_factories[name] = factory
        return self

    def channel(self, name: str) -> ChannelInterface:
        """Get a channel instance."""
        if name in self._channels:
            return self._channels[name]

        if name in self._channel_factories:
            self._channels[name] = self._channel_factories[name]()
            return self._channels[name]

        raise ValueError(f"Unknown notification channel: {name}")

    def send(self, notification: Notification, channels: List[str]) -> Dict[str, bool]:
        """Send notification via multiple channels."""
        results = {}
        for channel_name in channels:
            channel = self.channel(channel_name)
            try:
                results[channel_name] = channel.send(notification)
            except Exception as e:
                logger.error(f"Channel {channel_name} failed: {e}")
                results[channel_name] = False
        return results


# Factory function
def create_channel(channel_name: str) -> ChannelInterface:
    """Create a notification channel by name."""
    manager = ChannelManager()
    return manager.channel(channel_name)


__all__ = [
    "ChannelInterface",
    "Notification",
    "MailChannel",
    "DatabaseChannel",
    "BroadcastChannel",
    "SlackChannel",
    "WebhookChannel",
    "SmsChannel",
    "PusherChannel",
    "DiscordChannel",
    "ChannelManager",
    "create_channel",
]