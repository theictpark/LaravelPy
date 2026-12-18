"""Base event class and utilities."""

from typing import Any, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime
import uuid


@dataclass
class Event:
    """Base event class."""

    # Event name (class name by default)
    name: str = ""

    # Event payload/data
    payload: Dict[str, Any] = field(default_factory=dict)

    # Timestamp when event was created
    created_at: datetime = field(default_factory=datetime.now)

    # Unique event ID
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    # Whether the event should be queued
    should_queue: bool = False

    # Queue connection name
    queue_connection: Optional[str] = None

    # Queue name
    queue_name: Optional[str] = None

    # Delay in seconds before processing
    delay: int = 0

    def __post_init__(self):
        if not self.name:
            self.name = self.__class__.__name__
        # Check if class inherits from ShouldQueue mixin
        if any(isinstance(base, type) and issubclass(base, ShouldQueue) for base in self.__class__.__mro__[1:]):
            self.should_queue = True

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for serialization."""
        return {
            "name": self.name,
            "payload": self.payload,
            "created_at": self.created_at.isoformat(),
            "id": self.id,
            "should_queue": self.should_queue,
            "queue_connection": self.queue_connection,
            "queue_name": self.queue_name,
            "delay": self.delay,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Event":
        """Create event from dictionary."""
        event = cls(
            name=data.get("name", ""),
            payload=data.get("payload", {}),
            id=data.get("id", uuid.uuid4().hex),
            should_queue=data.get("should_queue", False),
            queue_connection=data.get("queue_connection"),
            queue_name=data.get("queue_name"),
            delay=data.get("delay", 0),
        )
        if "created_at" in data:
            event.created_at = datetime.fromisoformat(data["created_at"])
        return event


class ShouldQueue:
    """Mixin to mark an event as queued."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.should_queue = True
        self.queue_connection = None
        self.queue_name = None
        self.delay = 0

    def on_queue(self, connection: Optional[str] = None, queue: Optional[str] = None) -> "ShouldQueue":
        """Set the queue connection and name."""
        self.queue_connection = connection
        self.queue_name = queue
        return self

    def with_delay(self, seconds: int) -> "ShouldQueue":
        """Set the delay for the queued event."""
        self.delay = seconds
        return self


class Dispatchable:
    """Mixin to provide dispatch functionality to events."""

    def dispatch(self, *args, **kwargs) -> Any:
        """Dispatch the event."""
        from laravelpy_events.dispatcher import get_dispatcher
        dispatcher = get_dispatcher()
        return dispatcher.dispatch(self, *args, **kwargs)

    def dispatch_sync(self, *args, **kwargs) -> Any:
        """Dispatch the event synchronously (not queued)."""
        from laravelpy_events.dispatcher import get_dispatcher
        dispatcher = get_dispatcher()
        return dispatcher.dispatch_sync(self, *args, **kwargs)