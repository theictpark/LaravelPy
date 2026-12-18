"""Notification for WelcomeNotification."""

from laravelpy_notifications import Notification
from laravelpy_notifications import MailChannel


class WelcomeNotification(Notification):
    """WelcomeNotification notification."""

    def via(self, notifiable) -> list:
        return [MailChannel()]

    def to_mail(self, notifiable):
        return ({"subject": "Notification", "message": "Hello!"})
