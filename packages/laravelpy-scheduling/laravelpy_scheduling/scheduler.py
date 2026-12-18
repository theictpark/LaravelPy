"""Main Scheduler class for running scheduled events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable
import threading
import logging

from laravelpy_core import Container
from laravelpy_scheduling.event import Event, Schedule
from laravelpy_scheduling.lock import Lock, InMemoryLock

logger = logging.getLogger(__name__)


@dataclass
class ScheduledEvent:
    """Record of a scheduled event that ran."""
    event: Event
    started_at: datetime
    finished_at: datetime | None = None
    success: bool = True
    error: str | None = None


class Scheduler:
    """Main scheduler class that manages and runs scheduled events."""

    def __init__(
        self,
        container: Container | None = None,
        lock: Lock | None = None,
    ):
        self.container = container
        self._schedule = Schedule()
        self._lock = lock or InMemoryLock()
        self._running = False
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._events_run: list[ScheduledEvent] = []
        self._interval = 60.0  # default check interval in seconds

    def schedule(self, callback: Callable[[Schedule], None]) -> None:
        """Define the schedule using a callback."""
        callback(self._schedule)

    def get_schedule(self) -> Schedule:
        """Get the schedule builder."""
        return self._schedule

    def get_events(self) -> list[Event]:
        """Get all scheduled events."""
        return self._schedule.get_events()

    def run_event(self, event: Event) -> bool:
        """Run a single scheduled event."""
        # Check environment
        if event.environment and self.container:
            try:
                from laravelpy_core.config import Config
                config = self.container.make(Config)
                app_env = config.get("app.env", "production")
                if app_env != event.environment:
                    logger.info(
                        f"Skipping event {event.description or event.command}: "
                        f"environment mismatch ({app_env} != {event.environment})"
                    )
                    return False
            except Exception:
                pass

        # Check overlap prevention
        if event.without_overlapping:
            event_lock = event.lock or self._lock
            lock_name = f"event:{event.description or hash(str(event.command))}"
            if not event_lock.acquire(lock_name, "scheduler", event.without_overlapping_ttl):
                logger.info(f"Skipping event {event.description or event.command}: already running")
                return False

        scheduled_event = ScheduledEvent(
            event=event,
            started_at=datetime.utcnow(),
        )
        self._events_run.append(scheduled_event)

        try:
            if callable(event.command):
                if self.container:
                    # Try to resolve dependencies
                    import inspect
                    sig = inspect.signature(event.command)
                    kwargs = {}
                    for param_name, param in sig.parameters.items():
                        try:
                            kwargs[param_name] = self.container.make(param.annotation)
                        except Exception:
                            if param.default == inspect.Parameter.empty:
                                raise
                    event.command(**kwargs)
                else:
                    event.command()
            else:
                # Run as console command
                logger.info(f"Running command: {event.command}")
                # In a real implementation, this would invoke the console kernel
                pass

            scheduled_event.finished_at = datetime.utcnow()
            scheduled_event.success = True
            logger.info(f"Event completed: {event.description or event.command}")
            return True
        except Exception as e:
            scheduled_event.finished_at = datetime.utcnow()
            scheduled_event.success = False
            scheduled_event.error = str(e)
            logger.error(f"Event failed: {event.description or event.command} - {e}")
            raise
        finally:
            if event.without_overlapping:
                event_lock = event.lock or self._lock
                lock_name = f"event:{event.description or hash(str(event.command))}"
                event_lock.release(lock_name, "scheduler")

    def run_pending(self) -> int:
        """Run all pending events."""
        count = 0
        now = datetime.utcnow()
        for event in self.get_events():
            if event.should_run(now):
                if self.run_event(event):
                    count += 1
                event.advance()
        return count

    def start(self, interval: float = 60.0) -> None:
        """Start the scheduler in a background thread."""
        if self._running:
            return

        self._interval = interval
        self._running = True
        self._stop_event.clear()

        def run_loop():
            while not self._stop_event.is_set():
                try:
                    self.run_pending()
                except Exception as e:
                    logger.error(f"Scheduler error: {e}")
                self._stop_event.wait(self._interval)

        self._thread = threading.Thread(target=run_loop, daemon=True)
        self._thread.start()
        logger.info("Scheduler started")

    def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5.0)
        logger.info("Scheduler stopped")

    def is_running(self) -> bool:
        """Check if scheduler is running."""
        return self._running

    def get_events_run(self) -> list[ScheduledEvent]:
        """Get list of events that have run."""
        return self._events_run


def create_scheduler(
    container: Container | None = None,
    lock: Lock | None = None,
) -> Scheduler:
    """Factory function to create a Scheduler."""
    return Scheduler(container, lock)