"""Event listener implementation."""

import inspect
from typing import Any, Callable, Dict, List, Optional, Union
from functools import wraps

from laravelpy_events.event import Event, ShouldQueue


class Listener:
    """Event listener wrapper."""

    def __init__(
        self,
        handler: Callable,
        event: Optional[str] = None,
        queue: Optional[str] = None,
        connection: Optional[str] = None,
        delay: int = 0,
        priority: int = 0,
    ):
        self._handler = handler
        self._event = event
        self._queue = queue
        self._connection = connection
        self._delay = delay
        self._wildcard = event is not None and "*" in event
        self._priority = priority

    @property
    def handler(self) -> Callable:
        return self._handler

    @property
    def event(self) -> Optional[str]:
        return self._event

    @property
    def queue(self) -> Optional[str]:
        return self._queue

    @property
    def connection(self) -> Optional[str]:
        return self._connection

    @property
    def delay(self) -> int:
        return self._delay

    @property
    def is_wildcard(self) -> bool:
        return self._wildcard

    @property
    def is_queued(self) -> bool:
        return self._queue is not None or self._connection is not None

    def handle(self, event: Event, *args, **kwargs) -> Any:
        """Handle the event."""
        # Check if handler accepts the event as first argument
        sig = inspect.signature(self._handler)
        params = list(sig.parameters.values())

        if params and params[0].annotation != inspect.Parameter.empty:
            # Handler expects typed event
            return self._handler(event, *args, **kwargs)
        elif len(params) == 1:
            # Handler expects single argument (the event)
            return self._handler(event, *args, **kwargs)
        elif len(params) == 0:
            # Handler takes no arguments
            return self._handler(*args, **kwargs)
        else:
            # Handler expects multiple arguments - pass event payload
            return self._handler(*event.payload.values(), *args, **kwargs)

    def matches(self, event_name: str) -> bool:
        """Check if this listener matches the event name."""
        if self._event is None:
            return True
        if self._wildcard:
            # Convert wildcard pattern to regex
            import re
            pattern = self._event.replace("*", ".*")
            return bool(re.match(f"^{pattern}$", event_name))
        return self._event == event_name


def listener(
    event: Optional[str] = None,
    queue: Optional[str] = None,
    connection: Optional[str] = None,
    delay: int = 0,
) -> Callable:
    """Decorator to register a function as an event listener."""

    def decorator(func: Callable) -> Listener:
        return Listener(
            handler=func,
            event=event,
            queue=queue,
            connection=connection,
            delay=delay,
        )

    return decorator


class ClosureListener:
    """Listener that wraps a closure/callable."""

    def __init__(self, closure: Callable, event: str):
        self._closure = closure
        self._event = event

    def handle(self, event: Event, *args, **kwargs) -> Any:
        return self._closure(event, *args, **kwargs)

    def matches(self, event_name: str) -> bool:
        return self._event == event_name