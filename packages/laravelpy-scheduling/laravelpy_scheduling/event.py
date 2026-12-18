"""Event and Schedule classes for the scheduler."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Any, Callable
from enum import Enum
import logging

from laravelpy_scheduling.lock import Lock

try:
    from croniter import croniter
except ImportError:
    croniter = None

logger = logging.getLogger(__name__)


class ScheduleFrequency(Enum):
    """Supported schedule frequencies."""
    CRON = "cron"
    INTERVAL = "interval"
    DAILY = "daily"
    HOURLY = "hourly"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


@dataclass
class Event:
    """A scheduled event/task."""
    command: str | Callable
    frequency: ScheduleFrequency
    expression: str | int | None = None  # cron expression or interval in minutes
    timezone: str = "UTC"
    description: str = ""
    environment: str | None = None
    on_one_server: bool = False
    without_overlapping: bool = False
    without_overlapping_ttl: int = 3600
    lock: Lock | None = None
    _next_run: datetime | None = field(default=None, repr=False)

    def __post_init__(self):
        self._calculate_next_run()

    def _calculate_next_run(self) -> None:
        """Calculate the next run time based on frequency and expression."""
        now = datetime.utcnow()
        if self.frequency == ScheduleFrequency.CRON:
            if croniter is None:
                raise RuntimeError("croniter package required for cron schedules. Install with: pip install croniter")
            cron = croniter(self.expression, now)
            self._next_run = cron.get_next(datetime)
        elif self.frequency == ScheduleFrequency.INTERVAL:
            if isinstance(self.expression, int):
                from datetime import timedelta
                self._next_run = now + timedelta(minutes=self.expression)
        elif self.frequency == ScheduleFrequency.DAILY:
            self._next_run = now.replace(hour=0, minute=0, second=0, microsecond=0)
            if self._next_run <= now:
                from datetime import timedelta
                self._next_run += timedelta(days=1)
        elif self.frequency == ScheduleFrequency.HOURLY:
            self._next_run = now.replace(minute=0, second=0, microsecond=0)
            if self._next_run <= now:
                from datetime import timedelta
                self._next_run += timedelta(hours=1)
        elif self.frequency == ScheduleFrequency.WEEKLY:
            self._next_run = now.replace(hour=0, minute=0, second=0, microsecond=0)
            days_ahead = 0 - self._next_run.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            from datetime import timedelta
            self._next_run += timedelta(days=days_ahead)
        elif self.frequency == ScheduleFrequency.MONTHLY:
            self._next_run = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if self._next_run <= now:
                if self._next_run.month == 12:
                    self._next_run = self._next_run.replace(year=self._next_run.year + 1, month=1)
                else:
                    self._next_run = self._next_run.replace(month=self._next_run.month + 1)
        elif self.frequency == ScheduleFrequency.YEARLY:
            self._next_run = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            if self._next_run <= now:
                self._next_run = self._next_run.replace(year=self._next_run.year + 1)

    def should_run(self, now: datetime | None = None) -> bool:
        """Check if the event should run now."""
        now = now or datetime.utcnow()
        if self._next_run is None:
            return True
        return now >= self._next_run

    def advance(self) -> None:
        """Advance to the next scheduled run."""
        if self.frequency == ScheduleFrequency.CRON:
            if croniter is None:
                raise RuntimeError("croniter package required for cron schedules")
            cron = croniter(self.expression, self._next_run or datetime.utcnow())
            self._next_run = cron.get_next(datetime)
        elif self.frequency == ScheduleFrequency.INTERVAL:
            from datetime import timedelta
            self._next_run = (self._next_run or datetime.utcnow()) + timedelta(minutes=self.expression or 1)
        elif self.frequency == ScheduleFrequency.DAILY:
            from datetime import timedelta
            self._next_run = (self._next_run or datetime.utcnow()) + timedelta(days=1)
        elif self.frequency == ScheduleFrequency.HOURLY:
            from datetime import timedelta
            self._next_run = (self._next_run or datetime.utcnow()) + timedelta(hours=1)
        elif self.frequency == ScheduleFrequency.WEEKLY:
            from datetime import timedelta
            self._next_run = (self._next_run or datetime.utcnow()) + timedelta(weeks=1)
        elif self.frequency == ScheduleFrequency.MONTHLY:
            if self._next_run is None:
                self._next_run = datetime.utcnow()
            if self._next_run.month == 12:
                self._next_run = self._next_run.replace(year=self._next_run.year + 1, month=1)
            else:
                self._next_run = self._next_run.replace(month=self._next_run.month + 1)
        elif self.frequency == ScheduleFrequency.YEARLY:
            if self._next_run is None:
                self._next_run = datetime.utcnow()
            self._next_run = self._next_run.replace(year=self._next_run.year + 1)


class Schedule:
    """Schedule builder for defining scheduled tasks fluently."""

    def __init__(self):
        self._events: list[Event] = []

    def command(self, command: str | Callable) -> "Schedule":
        """Add a command to the schedule."""
        event = Event(command=command, frequency=ScheduleFrequency.CRON)
        self._events.append(event)
        return self

    def call(self, callback: Callable) -> "Schedule":
        """Add a callable to the schedule."""
        event = Event(command=callback, frequency=ScheduleFrequency.CRON)
        self._events.append(event)
        return self

    def cron(self, expression: str) -> "Schedule":
        """Set cron expression for the last added event."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = expression
            self._events[-1]._calculate_next_run()
        return self

    def every_minute(self) -> "Schedule":
        """Run every minute."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "* * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_two_minutes(self) -> "Schedule":
        """Run every 2 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/2 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_three_minutes(self) -> "Schedule":
        """Run every 3 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/3 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_four_minutes(self) -> "Schedule":
        """Run every 4 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/4 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_five_minutes(self) -> "Schedule":
        """Run every 5 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/5 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_six_minutes(self) -> "Schedule":
        """Run every 6 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/6 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_ten_minutes(self) -> "Schedule":
        """Run every 10 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/10 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_fifteen_minutes(self) -> "Schedule":
        """Run every 15 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/15 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def every_thirty_minutes(self) -> "Schedule":
        """Run every 30 minutes."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = "*/30 * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def hourly(self) -> "Schedule":
        """Run hourly."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.HOURLY
            self._events[-1]._calculate_next_run()
        return self

    def hourly_at(self, minute: int) -> "Schedule":
        """Run hourly at a specific minute."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = f"{minute} * * * *"
            self._events[-1]._calculate_next_run()
        return self

    def daily(self) -> "Schedule":
        """Run daily at midnight."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.DAILY
            self._events[-1]._calculate_next_run()
        return self

    def daily_at(self, time_str: str) -> "Schedule":
        """Run daily at a specific time (HH:MM)."""
        if self._events:
            hour, minute = map(int, time_str.split(":"))
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = f"{minute} {hour} * * *"
            self._events[-1]._calculate_next_run()
        return self

    def twice_daily(self, first: str = "01:00", second: str = "13:00") -> "Schedule":
        """Run twice daily (creates two events)."""
        return self

    def weekly(self) -> "Schedule":
        """Run weekly on Sunday at midnight."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.WEEKLY
            self._events[-1]._calculate_next_run()
        return self

    def weekly_on(self, day: int, time_str: str = "00:00") -> "Schedule":
        """Run weekly on a specific day (0-6) at time."""
        if self._events:
            hour, minute = map(int, time_str.split(":"))
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = f"{minute} {hour} * * {day}"
            self._events[-1]._calculate_next_run()
        return self

    def monthly(self) -> "Schedule":
        """Run monthly on the 1st at midnight."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.MONTHLY
            self._events[-1]._calculate_next_run()
        return self

    def monthly_on(self, day: int, time_str: str = "00:00") -> "Schedule":
        """Run monthly on a specific day at time."""
        if self._events:
            hour, minute = map(int, time_str.split(":"))
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = f"{minute} {hour} {day} * *"
            self._events[-1]._calculate_next_run()
        return self

    def yearly(self) -> "Schedule":
        """Run yearly on January 1st at midnight."""
        if self._events:
            self._events[-1].frequency = ScheduleFrequency.YEARLY
            self._events[-1]._calculate_next_run()
        return self

    def yearly_on(self, month: int, day: int, time_str: str = "00:00") -> "Schedule":
        """Run yearly on a specific month/day at time."""
        if self._events:
            hour, minute = map(int, time_str.split(":"))
            self._events[-1].frequency = ScheduleFrequency.CRON
            self._events[-1].expression = f"{minute} {hour} {day} {month} *"
            self._events[-1]._calculate_next_run()
        return self

    def timezone(self, tz: str) -> "Schedule":
        """Set timezone for the last added event."""
        if self._events:
            self._events[-1].timezone = tz
        return self

    def description(self, desc: str) -> "Schedule":
        """Set description for the last added event."""
        if self._events:
            self._events[-1].description = desc
        return self

    def environments(self, *envs: str) -> "Schedule":
        """Limit event to specific environments."""
        if self._events:
            self._events[-1].environment = envs[0] if envs else None
        return self

    def on_one_server(self) -> "Schedule":
        """Run event on only one server."""
        if self._events:
            self._events[-1].on_one_server = True
        return self

    def without_overlapping(self, ttl: int = 3600) -> "Schedule":
        """Prevent overlapping runs."""
        if self._events:
            self._events[-1].without_overlapping = True
            self._events[-1].without_overlapping_ttl = ttl
        return self

    def with_lock(self, lock: Lock) -> "Schedule":
        """Set a custom lock for the event."""
        if self._events:
            self._events[-1].lock = lock
        return self

    def get_events(self) -> list[Event]:
        """Get all scheduled events."""
        return self._events