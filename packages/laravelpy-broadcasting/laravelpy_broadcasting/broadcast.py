"""Broadcast event with ShouldBroadcast support."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Union
import uuid
import logging

from laravelpy_core import Container
from laravelpy_broadcasting.channel import BroadcastChannel, PrivateChannel, PresenceChannel


@dataclass
class BroadcastEvent:
    """Event class for broadcasting with ShouldBroadcast support."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event: str = ""  # The event class name
    broadcast_on: List[Channel] = field(default_factory=list)
    broadcast_to: str | None = None  # Channel name pattern
    should_broadcast: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.broadcast_on is None:
            self.broadcast_on = []

    def broadcast_on_channels(self, channels: List[Channel]) -> "BroadcastEvent":
        """Set the channels to broadcast on."""
        self.broadcast_on = channels
        return self

    def to_array(self) -> Dict[str, Any]:
        """Convert event to array for serialization."""
        return {
            "id": self.id,
            "event": self.event,
            "should_broadcast": self.should_broadcast,
            "metadata": self.metadata,
            "broadcast_on": [
                {
                    "name": ch.name,
                    "type": ch.__class__.__name__,
                }
                for ch in self.broadcast_on
            ],
        }

    def to_json(self) -> str:
        """Convert event to JSON."""
        import json
        return json.dumps(self.to_array())


class BroadcastManager:
    """Manager for handling broadcast events and channels."""

    def __init__(self, container: Container | None = None):
        self.container = container
        self._channels: Dict[str, Channel] = {}
        self._event_handlers: Dict[str, List[Callable]] = {}

    def channel(self, name: str, channel: Channel | None = None) -> Channel:
        """Get or create a channel by name."""
        if name in self._channels:
            return self._channels[name]

        if channel is not None:
            self._channels[name] = channel
        else:
            # Default to broadcast channel
            self._channels[name] = BroadcastChannel(name=name)

        return self._channels[name]

    def through(self, channels: List[str]) -> "BroadcastManager":
        """Set the channels to broadcast through."""
        # Store for later use
        return self

    def register_event_handler(self, event_type: str, handler: Callable) -> "BroadcastManager":
        """Register a handler for a specific event type."""
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)
        return self

    def fire(self, event: BroadcastEvent) -> None:
        """Fire a broadcast event to all registered channels."""
        # Get channels to broadcast on
        channels_to_broadcast = event.broadcast_on if event.broadcast_on else []

        if not channels_to_broadcast:
            # Use default channels
            channels_to_broadcast = list(self._channels.values())

        # Fire to each channel
        for channel in channels_to_broadcast:
            try:
                # In a real implementation, we'd have the actual event payload
                # For now, just log the broadcast
                logger.info(f"Firing event '{event.event}' on channel '{channel.name}'")
            except Exception as e:
                logger.error(f"Error firing event on channel '{channel.name}': {e}")

    def get_channels(self) -> Dict[str, Channel]:
        """Get all registered channels."""
        return self._channels


def create_broadcast_manager(
    container: Container | None = None,
) -> BroadcastManager:
    """Factory function to create a BroadcastManager."""
    return BroadcastManager(container)