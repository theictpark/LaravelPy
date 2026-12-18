"""Listener for SendWelcomeEmailListener."""

from laravelpy_events import Listener
from app.Events.UserRegistered import UserRegistered


class SendWelcomeEmailListener(Listener):
    """SendWelcomeEmailListener listener."""

    def handle(self, event: UserRegistered) -> None:
        """Handle the event."""
        pass
