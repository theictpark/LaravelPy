"""Event for UserRegistered."""

from laravelpy_events import Event
from dataclasses import dataclass


@dataclass
class UserRegistered(Event):
    """UserRegistered event."""

    # data: str = ""
    pass
