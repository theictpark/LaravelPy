"""Notification base class and subclasses (Laravel-style)."""

from dataclasses import dataclass, field
from typing import Any
from laravelpy_mail.message import Message


@dataclass
class Notification:
    """Base notification class (Laravel-style)."""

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
class MailNotification(Notification):
    """Mail notification - sends an email."""

    subject: str = ""
    from_email: str | None = None
    from_name: str | None = None
    to_address: str | None = None
    cc: list[str] = field(default_factory=list)
    bcc: list[str] = field(default_factory=list)
    text: str | None = None
    html: str | None = None
    attachments: list[Any] = field(default_factory=list)

    def via(self, model: Any) -> list[str]:
        return ["mail"]

    def toMailMessage(self) -> Message:
        """Convert to mail message."""
        message = Message(
            subject=self.subject,
            from_email=self.from_email,
            to=[self.to_address] if self.to_address else [],
            text=self.text,
            html=self.html,
        )
        return message

    def toChannel(self, channel: str = "mail") -> Any:
        """Convert to channel envelope."""
        if channel == "mail":
            return self.toMailMessage()
        return None


@dataclass
class DatabaseNotification(Notification):
    """Database notification - stores in database."""

    def via(self, model: Any) -> list[str]:
        return ["database"]

    def toDatabase(self) -> dict[str, Any]:
        """Convert to database format."""
        base = super().toDatabase()
        return {
            "id": self.id,
            "type": self.type,
            "data": dict(self.data),
            "user_id": self.user_id,
            "notifiable_type": self.notifiable_type,
            "notifiable_id": self.notifiable_id,
        }


@dataclass
class BroadcastNotification(Notification):
    """Broadcast notification - broadcasts via websockets."""

    def via(self, model: Any) -> list[str]:
        return ["broadcast"]

    def toArray(self) -> dict[str, Any]:
        """Convert to array for broadcasting."""
        base = super().toArray()
        return {
            "id": base.get("id"),
            "type": base.get("type"),
            "data": base.get("data"),
            "user_id": base.get("user_id"),
            "notifiable_type": base.get("notifiable_type"),
            "notifiable_id": base.get("notifiable_id"),
        }