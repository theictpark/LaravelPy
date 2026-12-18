"""Tests for the laravelpy-events package."""

import pytest
from typing import Dict, Any

from laravelpy_events.event import Event, ShouldQueue, Dispatchable
from laravelpy_events.listener import Listener, listener
from laravelpy_events.subscriber import Subscriber
from laravelpy_events.dispatcher import Dispatcher, get_dispatcher, set_dispatcher, EventFake


class TestEvent:
    """Tests for the Event class."""

    def test_basic_event(self):
        event = Event(name="test.event", payload={"key": "value"})
        assert event.name == "test.event"
        assert event.payload == {"key": "value"}
        assert event.id is not None
        assert event.created_at is not None

    def test_event_auto_name(self):
        class CustomEvent(Event):
            pass

        event = CustomEvent(payload={"data": "test"})
        assert event.name == "CustomEvent"

    def test_event_to_dict(self):
        event = Event(name="test.event", payload={"key": "value"})
        data = event.to_dict()
        assert data["name"] == "test.event"
        assert data["payload"] == {"key": "value"}
        assert "id" in data
        assert "created_at" in data

    def test_event_from_dict(self):
        original = Event(name="test.event", payload={"key": "value"})
        data = original.to_dict()
        restored = Event.from_dict(data)
        assert restored.name == original.name
        assert restored.payload == original.payload
        assert restored.id == original.id

    def test_should_queue_mixin(self):
        class QueuedEvent(Event, ShouldQueue):
            pass

        event = QueuedEvent(payload={})
        assert event.should_queue is True
        assert event.queue_connection is None
        assert event.queue_name is None

    def test_should_queue_on_queue(self):
        class QueuedEvent(Event, ShouldQueue):
            pass

        event = QueuedEvent(payload={}).on_queue("redis", "emails")
        assert event.queue_connection == "redis"
        assert event.queue_name == "emails"

    def test_should_queue_delay(self):
        class QueuedEvent(Event, ShouldQueue):
            pass

        event = QueuedEvent(payload={}).with_delay(60)
        assert event.delay == 60


class TestListener:
    """Tests for the Listener class."""

    def test_basic_listener(self):
        def handler(event):
            return "handled"

        listener_obj = Listener(handler=handler, event="test.event")
        event = Event(name="test.event", payload={})
        assert listener_obj.handle(event) == "handled"

    def test_listener_with_payload_args(self):
        def handler(name, email):
            return f"{name} <{email}>"

        listener_obj = Listener(handler=handler, event="user.created")
        event = Event(name="user.created", payload={"name": "John", "email": "john@example.com"})
        assert listener_obj.handle(event) == "John <john@example.com>"

    def test_listener_matches(self):
        listener_obj = Listener(handler=lambda e: None, event="test.event")
        assert listener_obj.matches("test.event") is True
        assert listener_obj.matches("other.event") is False

    def test_wildcard_listener(self):
        listener_obj = Listener(handler=lambda e: None, event="user.*")
        assert listener_obj.matches("user.created") is True
        assert listener_obj.matches("user.updated") is True
        assert listener_obj.matches("user.deleted") is True
        assert listener_obj.matches("post.created") is False

    def test_listener_decorator(self):
        @listener("test.event")
        def handle_test(event):
            return "decorated"

        assert isinstance(handle_test, Listener)
        assert handle_test.event == "test.event"

    def test_listener_decorator_with_queue(self):
        @listener("test.event", queue="emails", connection="redis", delay=10)
        def handle_test(event):
            return "queued"

        assert handle_test.queue == "emails"
        assert handle_test.connection == "redis"
        assert handle_test.delay == 10


class TestDispatcher:
    """Tests for the Dispatcher class."""

    def setup_method(self):
        """Set up a fresh dispatcher for each test."""
        self.dispatcher = Dispatcher()
        set_dispatcher(self.dispatcher)

    def test_listen_and_dispatch(self):
        results = []

        def handler(event):
            results.append(event.payload.get("value"))

        self.dispatcher.listen("test.event", handler)
        self.dispatcher.dispatch("test.event", {"value": "hello"})

        assert results == ["hello"]

    def test_dispatch_with_event_object(self):
        results = []

        def handler(event):
            results.append(event.payload.get("value"))

        self.dispatcher.listen("test.event", handler)
        event = Event(name="test.event", payload={"value": "world"})
        self.dispatcher.dispatch(event)

        assert results == ["world"]

    def test_multiple_listeners(self):
        results = []

        def handler1(event):
            results.append("handler1")

        def handler2(event):
            results.append("handler2")

        self.dispatcher.listen("test.event", handler1)
        self.dispatcher.listen("test.event", handler2)
        self.dispatcher.dispatch("test.event", {})

        assert results == ["handler1", "handler2"]

    def test_wildcard_listeners(self):
        results = []

        def wildcard_handler(event):
            results.append(f"wildcard:{event.name}")

        def exact_handler(event):
            results.append("exact")

        self.dispatcher.listen("user.*", wildcard_handler)
        self.dispatcher.listen("user.created", exact_handler)
        self.dispatcher.dispatch("user.created", {})

        assert "wildcard:user.created" in results
        assert "exact" in results

    def test_dispatch_sync(self):
        results = []

        def handler(event):
            results.append("sync")

        self.dispatcher.listen("test.event", handler)
        self.dispatcher.dispatch_sync("test.event", {})

        assert results == ["sync"]

    def test_dispatch_halt(self):
        results = []

        def handler1(event):
            results.append("handler1")
            return "continue"  # Don't halt

        def handler2(event):
            results.append("handler2")
            return False  # Halt on False

        def handler3(event):
            results.append("handler3")

        # Register with explicit priority to ensure order
        self.dispatcher.listen("test.event", handler1, priority=10)
        self.dispatcher.listen("test.event", handler2, priority=5)
        self.dispatcher.listen("test.event", handler3, priority=0)
        self.dispatcher.dispatch("test.event", {}, halt=True)

        assert results == ["handler1", "handler2"]

    def test_dispatch_until(self):
        def handler1(event):
            return None

        def handler2(event):
            return "found"

        def handler3(event):
            return "also found"

        self.dispatcher.listen("test.event", handler1)
        self.dispatcher.listen("test.event", handler2)
        self.dispatcher.listen("test.event", handler3)

        result = self.dispatcher.dispatch_until("test.event", {})
        assert result == "found"

    def test_forget_listener(self):
        results = []

        def handler(event):
            results.append("called")

        self.dispatcher.listen("test.event", handler)
        self.dispatcher.dispatch("test.event", {})
        assert len(results) == 1

        self.dispatcher.forget("test.event", handler)
        self.dispatcher.dispatch("test.event", {})
        assert len(results) == 1  # Not called again

    def test_flush(self):
        def handler(event):
            pass

        self.dispatcher.listen("test.event", handler)
        self.dispatcher.flush()
        listeners = self.dispatcher.get_listeners("test.event")
        assert listeners == {"test.event": []}

    def test_get_listeners(self):
        def handler(event):
            pass

        self.dispatcher.listen("test.event", handler)
        listeners = self.dispatcher.get_listeners("test.event")
        assert "test.event" in listeners
        assert len(listeners["test.event"]) == 1


class TestEventFake:
    """Tests for the EventFake testing helper."""

    def setup_method(self):
        self.dispatcher = Dispatcher()
        set_dispatcher(self.dispatcher)

    def test_fake_context_manager(self):
        with self.dispatcher.fake() as fake:
            self.dispatcher.dispatch("test.event", {"value": "hello"})
            self.dispatcher.dispatch("other.event", {"value": "world"})

            fake.assert_dispatched("test.event")
            fake.assert_dispatched("other.event")

        # After context, real dispatcher is restored
        self.dispatcher.dispatch("test.event", {})

    def test_assert_dispatched_with_callback(self):
        with self.dispatcher.fake() as fake:
            self.dispatcher.dispatch("user.created", {"name": "John", "email": "john@example.com"})
            self.dispatcher.dispatch("user.created", {"name": "Jane", "email": "jane@example.com"})

            fake.assert_dispatched("user.created", lambda e: e.payload.get("name") == "John")

    def test_assert_not_dispatched(self):
        with self.dispatcher.fake() as fake:
            self.dispatcher.dispatch("test.event", {})
            fake.assert_not_dispatched("other.event")

    def test_assert_dispatched_times(self):
        with self.dispatcher.fake() as fake:
            self.dispatcher.dispatch("test.event", {})
            self.dispatcher.dispatch("test.event", {})
            self.dispatcher.dispatch("test.event", {})
            fake.assert_dispatched_times("test.event", 3)

    def test_get_dispatched(self):
        with self.dispatcher.fake() as fake:
            self.dispatcher.dispatch("test.event", {"value": 1})
            self.dispatcher.dispatch("other.event", {"value": 2})

            dispatched = fake.get_dispatched()
            assert len(dispatched) == 2
            assert dispatched[0].name == "test.event"
            assert dispatched[1].name == "other.event"


class TestSubscriber:
    """Tests for the Subscriber class."""

    def setup_method(self):
        self.dispatcher = Dispatcher()
        set_dispatcher(self.dispatcher)

    def test_subscriber_registration(self):
        class UserSubscriber(Subscriber):
            def subscribe(self, dispatcher):
                dispatcher.listen("user.created", self.on_user_created)
                dispatcher.listen("user.updated", self.on_user_updated)

            def on_user_created(self, event):
                return "created"

            def on_user_updated(self, event):
                return "updated"

        subscriber = UserSubscriber()
        self.dispatcher.subscribe(subscriber)

        results = self.dispatcher.dispatch_sync("user.created", {})
        assert "created" in results

        results = self.dispatcher.dispatch_sync("user.updated", {})
        assert "updated" in results

    def test_subscriber_class_registration(self):
        class PostSubscriber(Subscriber):
            def subscribe(self, dispatcher):
                dispatcher.listen("post.created", self.handle)

            def handle(self, event):
                return "post_handled"

        # Register by class
        self.dispatcher.subscribe(PostSubscriber)

        results = self.dispatcher.dispatch_sync("post.created", {})
        assert "post_handled" in results


class TestQueuedEvent:
    """Tests for queued events."""

    def setup_method(self):
        self.dispatcher = Dispatcher()
        set_dispatcher(self.dispatcher)

    def test_queued_event_not_dispatched_sync(self):
        class QueuedEvent(Event, ShouldQueue):
            pass

        results = []

        def handler(event):
            results.append("handled")

        self.dispatcher.listen("queued.event", handler)

        # Dispatch queued event - should not call handler synchronously
        event = QueuedEvent(name="queued.event", payload={})
        self.dispatcher.dispatch(event)

        # Handler should not be called without queue resolver
        assert results == []

    def test_queued_event_with_queue_resolver(self):
        class QueuedEvent(Event, ShouldQueue):
            pass

        results = []

        def handler(event):
            results.append("handled")

        self.dispatcher.listen("queued.event", handler)

        # Mock queue resolver
        class MockQueue:
            def push(self, job, payload, connection=None, queue=None, delay=0):
                # Simulate immediate processing
                from laravelpy_events.dispatcher import QueuedEventHandler
                QueuedEventHandler.handle(payload)

        self.dispatcher.set_queue_resolver(lambda conn, q: MockQueue())

        event = QueuedEvent(name="queued.event", payload={"test": "data"})
        self.dispatcher.dispatch(event)

        assert results == ["handled"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])