"""laravelpy-notifications: Mail, Database, Broadcast, and Custom notification channels."""

from laravelpy_notifications.manager import NotificationManager
from laravelpy_notifications.channels import (
    MailChannel,
    DatabaseChannel,
    BroadcastChannel,
    ChannelInterface,
    SlackChannel,
    WebhookChannel,
    SmsChannel,
    PusherChannel,
    DiscordChannel,
    ChannelManager,
    create_channel,
)
from laravelpy_notifications.notification import (
    Notification,
    MailNotification,
    DatabaseNotification,
    BroadcastNotification,
)
from laravelpy_notifications.fake import NotificationFake, get_notification_fake, reset_notification_fake

__all__ = [
    "NotificationManager",
    "Notification",
    "MailNotification",
    "DatabaseNotification",
    "BroadcastNotification",
    "MailChannel",
    "DatabaseChannel",
    "BroadcastChannel",
    "ChannelInterface",
    "SlackChannel",
    "WebhookChannel",
    "SmsChannel",
    "PusherChannel",
    "DiscordChannel",
    "ChannelManager",
    "create_channel",
    "NotificationFake",
    "get_notification_fake",
    "reset_notification_fake",
]

__version__ = "0.1.0"