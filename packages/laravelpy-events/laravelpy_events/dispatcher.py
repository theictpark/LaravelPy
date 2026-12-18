"""Event dispatcher implementation."""

import threading
from typing import Any, Callable, Dict, List, Optional, Union
from collections import defaultdict
from contextlib import contextmanager
import inspect

from laravelpy_events.event import Event, ShouldQueue, Dispatchable
from laravelpy_events.listener import Listener, ClosureListener
from laravelpy_events.subscriber import Subscriber


# Global dispatcher instance
_dispatcher_instance: Optional["Dispatcher"] = None
_dispatcher_lock = threading.Lock()


def get_dispatcher() -> "Dispatcher":
    """Get the global dispatcher instance."""
    global _dispatcher_instance
    with _dispatcher_lock:
        if _dispatcher_instance is None:
            _dispatcher_instance = Dispatcher()
        return _dispatcher_instance


def set_dispatcher(dispatcher: "Dispatcher") -> None:
    """Set the global dispatcher instance."""
    global _dispatcher_instance
    with _dispatcher_lock:
        _dispatcher_instance = dispatcher


class Dispatcher:
    """Event dispatcher for managing event listeners and subscribers."""

    def __init__(self):
        self._listeners: Dict[str, List[Listener]] = defaultdict(list)
        self._wildcard_listeners: List[Listener] = []
        self._subscribers: List[Subscriber] = []
        self._queue_resolver: Optional[Callable] = None

    def listen(
        self,
        event: Union[str, List[str]],
        handler: Union[Callable, Listener],
        queue: Optional[str] = None,
        connection: Optional[str] = None,
        delay: int = 0,
        priority: int = 0,
    ) -> None:
        """Register a listener for an event."""
        if isinstance(event, list):
            for e in event:
                self.listen(e, handler, queue=queue, connection=connection, delay=delay, priority=priority)
            return

        if isinstance(handler, Listener):
            listener = handler
        else:
            listener = Listener(
                handler=handler,
                event=event,
                queue=queue,
                connection=connection,
                delay=delay,
                priority=priority,
            )

        if listener.is_wildcard:
            self._wildcard_listeners.append(listener)
        else:
            self._listeners[event].append(listener)

        # Sort by priority (higher priority first)
        if not listener.is_wildcard:
            self._listeners[event].sort(key=lambda l: -l._priority)

    def listen_once(self, event: str, handler: Callable) -> None:
        """Register a listener that will only be called once."""

        def wrapper(*args, **kwargs):
            self.forget(event, wrapper)
            return handler(*args, **kwargs)

        self.listen(event, wrapper)

    def subscribe(self, subscriber: Union[Subscriber, type]) -> None:
        """Register an event subscriber."""
        if inspect.isclass(subscriber):
            subscriber = subscriber()
        if isinstance(subscriber, Subscriber):
            subscriber.subscribe(self)
            self._subscribers.append(subscriber)

    def dispatch(
        self,
        event: Union[str, Event, object],
        payload: Optional[Dict[str, Any]] = None,
        halt: bool = False,
    ) -> Any:
        """Dispatch an event to all registered listeners."""
        # Convert string to Event
        if isinstance(event, str):
            event_obj = Event(name=event, payload=payload or {})
        elif isinstance(event, Event):
            event_obj = event
        else:
            # Assume it's an object with event data
            event_obj = Event(name=event.__class__.__name__, payload=vars(event))

        # Check if event should be queued
        if getattr(event_obj, "should_queue", False):
            queued = self._queue_event(event_obj)
            if queued is not None:
                return queued
            # If no queue resolver, don't dispatch synchronously
            return None

        return self.dispatch_sync(event_obj, halt=halt)

    def dispatch_sync(
        self,
        event: Union[str, Event, object],
        payload: Optional[Dict[str, Any]] = None,
        halt: bool = False,
    ) -> Any:
        """Dispatch an event synchronously."""
        if isinstance(event, str):
            event_obj = Event(name=event, payload=payload or {})
        elif isinstance(event, Event):
            event_obj = event
        else:
            event_obj = Event(name=event.__class__.__name__, payload=vars(event))

        responses = []

        # Get all matching listeners
        listeners = self._get_listeners_for_event(event_obj.name)

        for listener in listeners:
            response = listener.handle(event_obj)

            responses.append(response)

            if halt and response is False:
                break

        return responses if responses else None

    def dispatch_until(
        self,
        event: Union[str, Event, object],
        payload: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Dispatch until a listener returns a non-None value."""
        if isinstance(event, str):
            event_obj = Event(name=event, payload=payload or {})
        elif isinstance(event, Event):
            event_obj = event
        else:
            event_obj = Event(name=event.__class__.__name__, payload=vars(event))

        listeners = self._get_listeners_for_event(event_obj.name)

        for listener in listeners:
            response = listener.handle(event_obj)
            if response is not None:
                return response

        return None

    def _get_listeners_for_event(self, event_name: str) -> List[Listener]:
        """Get all listeners for an event, including wildcard listeners."""
        listeners = []

        # Add exact match listeners
        if event_name in self._listeners:
            listeners.extend(self._listeners[event_name])

        # Add wildcard listeners that match
        for listener in self._wildcard_listeners:
            if listener.matches(event_name):
                listeners.append(listener)

        # Sort by priority
        listeners.sort(key=lambda l: -getattr(l, "_priority", 0))
        return listeners

    def _queue_event(self, event: Event) -> None:
        """Queue an event for later processing."""
        if self._queue_resolver:
            queue = self._queue_resolver(
                event.queue_connection,
                event.queue_name,
            )
            if queue:
                queue.push(
                    "laravelpy_events.QueuedEventHandler",
                    event.to_dict(),
                    connection=event.queue_connection,
                    queue=event.queue_name,
                    delay=event.delay,
                )

    def forget(self, event: str, handler: Callable) -> None:
        """Remove a listener for an event."""
        if event in self._listeners:
            self._listeners[event] = [
                l for l in self._listeners[event] if l.handler != handler
            ]

    def forget_wildcard(self, handler: Callable) -> None:
        """Remove a wildcard listener."""
        self._wildcard_listeners = [
            l for l in self._wildcard_listeners if l.handler != handler
        ]

    def set_queue_resolver(self, resolver: Callable) -> None:
        """Set the queue resolver for queued events."""
        self._queue_resolver = resolver

    def get_listeners(self, event: Optional[str] = None) -> Dict[str, List[Listener]]:
        """Get all registered listeners."""
        if event:
            return {event: self._get_listeners_for_event(event)}
        return dict(self._listeners)

    def flush(self) -> None:
        """Remove all listeners and subscribers."""
        self._listeners.clear()
        self._wildcard_listeners.clear()
        self._subscribers.clear()

    @contextmanager
    def fake(self):
        """Context manager for faking events in tests."""
        fake = EventFake(self)
        try:
            yield fake
        finally:
            fake.restore()


class EventFake:
    """Fake event dispatcher for testing."""

    def __init__(self, dispatcher: Dispatcher):
        self._dispatcher = dispatcher
        self._dispatched: List[Event] = []
        self._original_dispatch = dispatcher.dispatch
        self._original_dispatch_sync = dispatcher.dispatch_sync

        # Replace dispatch methods
        dispatcher.dispatch = self._fake_dispatch
        dispatcher.dispatch_sync = self._fake_dispatch_sync

    def _fake_dispatch(self, event, payload=None, halt=False):
        if isinstance(event, str):
            event_obj = Event(name=event, payload=payload or {})
        elif isinstance(event, Event):
            event_obj = event
        else:
            event_obj = Event(name=event.__class__.__name__, payload=vars(event))

        self._dispatched.append(event_obj)
        return []

    def _fake_dispatch_sync(self, event, payload=None, halt=False):
        return self._fake_dispatch(event, payload, halt)

    def assert_dispatched(self, event_class: Union[type, str], callback: Optional[Callable] = None) -> None:
        """Assert that an event was dispatched."""
        event_name = event_class if isinstance(event_class, str) else event_class.__name__
        for event in self._dispatched:
            if (isinstance(event_class, type) and isinstance(event, event_class)) or event.name == event_name:
                if callback is None or callback(event):
                    return
        raise AssertionError(f"Event {event_name} was not dispatched")

    def assert_not_dispatched(self, event_class: Union[type, str]) -> None:
        """Assert that an event was not dispatched."""
        event_name = event_class if isinstance(event_class, str) else event_class.__name__
        for event in self._dispatched:
            if (isinstance(event_class, type) and isinstance(event, event_class)) or event.name == event_name:
                raise AssertionError(f"Event {event_name} was dispatched")

    def assert_dispatched_times(self, event_class: Union[type, str], count: int) -> None:
        """Assert that an event was dispatched a specific number of times."""
        event_name = event_class if isinstance(event_class, str) else event_class.__name__
        dispatched_count = sum(
            1 for e in self._dispatched
            if (isinstance(event_class, type) and isinstance(e, event_class)) or e.name == event_name
        )
        if dispatched_count != count:
            raise AssertionError(
                f"Event {event_name} was dispatched {dispatched_count} times, expected {count}"
            )

    def get_dispatched(self) -> List[Event]:
        """Get all dispatched events."""
        return self._dispatched.copy()

    def restore(self) -> None:
        """Restore the original dispatcher methods."""
        self._dispatcher.dispatch = self._original_dispatch
        self._dispatcher.dispatch_sync = self._original_dispatch_sync


class QueuedEventHandler:
    """Handler for queued events."""

    @staticmethod
    def handle(payload: Dict[str, Any]) -> None:
        """Handle a queued event."""
        event = Event.from_dict(payload)
        dispatcher = get_dispatcher()
        dispatcher.dispatch_sync(event)