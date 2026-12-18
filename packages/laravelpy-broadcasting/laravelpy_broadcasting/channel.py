"""Broadcasting channels implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable
import logging

from laravelpy_core import Container

logger = logging.getLogger(__name__)


class ChannelType:
    """Channel type constants."""
    BROADCAST = "broadcast"
    PRIVATE = "private"
    PRESENCE = "presence"


class Channel(ABC):
    """Base interface for broadcasting channels."""

    @abstractmethod
    def send(self, event: "BroadcastEvent", payload: Dict[str, Any]) -> bool:
        """Send an event through this channel."""
        pass

    @abstractmethod
    def is_private(self) -> bool:
        """Check if this is a private channel."""
        pass

    @abstractmethod
    def is_presence(self) -> bool:
        """Check if this is a presence channel."""
        pass

    def authorize(self, user: Any, event: "BroadcastEvent") -> bool:
        """Authorize the user for this event. Default allows all."""
        return True


@dataclass
class BroadcastChannel(Channel):
    """Broadcast channel - public, no authorization needed."""

    name: str = "channel"

    def send(self, event: "BroadcastEvent", payload: Dict[str, Any]) -> bool:
        """Send event on broadcast channel."""
        logger.info(f"Broadcasting event '{event.event}' on channel '{self.name}'")
        # In a real implementation, this would push to Redis/websockets
        return True

    def is_private(self) -> bool:
        return False

    def is_presence(self) -> bool:
        return False


@dataclass
class PrivateChannel(Channel):
    """Private channel - requires authorization based on user ID."""

    name: str = "private"

    def send(self, event: "BroadcastEvent", payload: Dict[str, Any]) -> bool:
        """Send event on private channel."""
        logger.info(f"Broadcasting event '{event.event}' on private channel '{self.name}'")
        return True

    def authorize(self, user: Any, event: "BroadcastEvent") -> bool:
        """Authorize based on user owning the resource."""
        # Default: allow if user has an ID
        return user is not None and hasattr(user, "id") and user.id is not None

    def is_private(self) -> bool:
        return True

    def is_presence(self) -> bool:
        return False


@dataclass
class PresenceChannel(PrivateChannel):
    """Presence channel - tracks who's online, requires authorization."""

    name: str = "presence"

    def send(self, event: "BroadcastEvent", payload: Dict[str, Any]) -> bool:
        """Send event on presence channel with online user tracking."""
        # Add online user info to payload
        if "online_users" not in payload:
            payload["online_users"] = []
        logger.info(f"Broadcasting event '{event.event}' on presence channel '{self.name}'")
        return True


__all__ = ["Channel", "BroadcastChannel", "PrivateChannel", "PresenceChannel"]