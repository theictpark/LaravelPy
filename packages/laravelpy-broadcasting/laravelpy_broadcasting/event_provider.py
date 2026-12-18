"""Event provider for broadcasting events."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type
import logging

from laravelpy_broadcasting.broadcast import BroadcastEvent
from laravelpy_broadcasting.channel import Channel, BroadcastChannel, PrivateChannel, PresenceChannel

logger = logging.getLogger(__name__)


@dataclass
class EventProvider:
    """Provider for broadcasting events.

    Handles finding the appropriate channels for an event
    and managing the broadcast logic.
    """

    broadcast_manager: Any = None
    _event_channels: Dict[str, List[Channel]] = field(default_factory=dict, repr=False)

    def channels(self, event: Any) -> List[Channel]:
        """Get the channels for a given event.

        In a real implementation, this would inspect the event class
        to determine which channels it should broadcast on.
        """
        # Default implementation - return broadcast channel
        channels = [BroadcastChannel(name="public")]

        # Try to get cached channels for this event type
        event_type = type(event).__name__
        if event_type in self._event_channels:
            return self._event_channels[event_type]

        # If broadcast manager is set and has channels configured
        if self.broadcast_manager is not None:
            # Get default broadcast channel
            default_channel = self.broadcast_manager.channel("broadcast")
            channels = [default_channel]

        # Cache and return
        event_type = type(event).__name__
        self._event_channels[event_type] = channels
        return channels

    def should_broadcast(self, event: Any) -> bool:
        """Check if the event should be broadcast."""
        # Default: always broadcast
        return True

    def register_event_channels(self, event_class: Type[Any], channels: List[Channel]) -> "EventProvider":
        """Register channels for a specific event class."""
        event_type = event_class.__name__
        self._event_channels[event_type] = channels
        return self