"""Event subscriber implementation."""

from typing import Any, Callable, Dict, List, Optional
from abc import ABC, abstractmethod
import inspect

from laravelpy_events.listener import Listener


class Subscriber(ABC):
    """Base class for event subscribers."""

    @abstractmethod
    def subscribe(self, dispatcher: "Dispatcher") -> None:
        """Register the subscribers with the dispatcher."""
        ...

    def get_subscribed_events(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get the events this subscriber listens to.

        Returns a dict mapping event names to list of listener configurations.
        Each listener config can have:
        - handler: method name (string)
        - priority: int (higher = earlier execution)
        - queue: queue name
        - connection: queue connection
        - delay: delay in seconds
        """
        return {}


class Dispatcher:
    """Event dispatcher - will be implemented in dispatcher.py"""

    pass