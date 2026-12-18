"""Job base class and related functionality."""

import abc
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Union
from datetime import datetime
from enum import Enum


class JobStatus(Enum):
    """Job status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class Job:
    """Base job class for queued jobs."""

    # Job class name
    job_class: str = ""

    # Job payload/data
    payload: Dict[str, Any] = field(default_factory=dict)

    # Queue connection
    connection: Optional[str] = None

    # Queue name
    queue: Optional[str] = None

    # Delay in seconds
    delay: int = 0

    # Number of attempts
    attempts: int = 0

    # Max attempts
    max_attempts: int = 3

    # Timeout in seconds
    timeout: int = 60

    # Job ID
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    # Creation timestamp
    created_at: datetime = field(default_factory=datetime.now)

    # Status
    status: JobStatus = JobStatus.PENDING

    # Exception if failed
    exception: Optional[str] = None

    # Exception traceback
    traceback: Optional[str] = None

    # Middleware
    middleware: List[str] = field(default_factory=list)

    # Chained jobs
    chained_jobs: List["Job"] = field(default_factory=list)

    # Batch ID
    batch_id: Optional[str] = None

    def __post_init__(self):
        if not self.job_class:
            self.job_class = self.__class__.__name__

    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary for serialization."""
        return {
            "job_class": self.job_class,
            "payload": self.payload,
            "connection": self.connection,
            "queue": self.queue,
            "delay": self.delay,
            "attempts": self.attempts,
            "max_attempts": self.max_attempts,
            "timeout": self.timeout,
            "id": self.id,
            "created_at": self.created_at.isoformat(),
            "status": self.status.value,
            "exception": self.exception,
            "traceback": self.traceback,
            "middleware": self.middleware,
            "chain": [job.to_dict() for job in self.chained_jobs],
            "batch_id": self.batch_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Job":
        """Create job from dictionary."""
        job = cls(
            job_class=data.get("job_class", ""),
            payload=data.get("payload", {}),
            connection=data.get("connection"),
            queue=data.get("queue"),
            delay=data.get("delay", 0),
            attempts=data.get("attempts", 0),
            max_attempts=data.get("max_attempts", 3),
            timeout=data.get("timeout", 60),
            id=data.get("id", uuid.uuid4().hex),
            status=JobStatus(data.get("status", "pending")),
            exception=data.get("exception"),
            traceback=data.get("traceback"),
            middleware=data.get("middleware", []),
            batch_id=data.get("batch_id"),
        )
        if "created_at" in data:
            job.created_at = datetime.fromisoformat(data["created_at"])

        # Restore chain
        chain_data = data.get("chain", [])
        job.chained_jobs = [cls.from_dict(c) for c in chain_data]

        return job

    def handle(self) -> Any:
        """Handle the job. Override in subclasses."""
        # Default implementation does nothing
        pass

    def failed(self, exception: Exception) -> None:
        """Called when the job fails. Override in subclasses."""
        pass

    def retry_after(self, seconds: int) -> None:
        """Set the job to retry after specified seconds."""
        self.delay = seconds
        self.status = JobStatus.RETRYING

    def release(self, delay: int = 0) -> None:
        """Release the job back to the queue."""
        self.delay = delay
        self.status = JobStatus.PENDING

    def delete(self) -> None:
        """Delete the job."""
        self.status = JobStatus.COMPLETED

    def fail(self, exception: Exception) -> None:
        """Mark the job as failed."""
        self.status = JobStatus.FAILED
        self.exception = str(exception)
        import traceback
        self.traceback = traceback.format_exc()

    def is_failed(self) -> bool:
        """Check if job has failed."""
        return self.status == JobStatus.FAILED

    def has_exceeded_max_attempts(self) -> bool:
        """Check if job has exceeded max attempts."""
        return self.attempts >= self.max_attempts

    def on_connection(self, connection: str) -> "Job":
        """Set the queue connection."""
        self.connection = connection
        return self

    def on_queue(self, queue: str) -> "Job":
        """Set the queue name."""
        self.queue = queue
        return self

    def with_delay(self, seconds: int) -> "Job":
        """Set the delay for the job."""
        self.delay = seconds
        return self

    def tries(self, attempts: int) -> "Job":
        """Set the maximum number of attempts."""
        self.max_attempts = attempts
        return self

    def timeout_after(self, seconds: int) -> "Job":
        """Set the timeout for the job."""
        self.timeout = seconds
        return self

    def chain(self, *jobs: "Job") -> "Job":
        """Chain jobs together."""
        self.chained_jobs.extend(jobs)
        return self

    def with_batch(self, batch_id: str) -> "Job":
        """Set the batch ID."""
        self.batch_id = batch_id
        return self


class ShouldQueue:
    """Mixin to mark a job as queued."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.should_queue = True

    def on_connection(self, connection: str) -> "ShouldQueue":
        """Set the queue connection."""
        self.connection = connection
        return self

    def on_queue(self, queue: str) -> "ShouldQueue":
        """Set the queue name."""
        self.queue = queue
        return self

    def with_delay(self, seconds: int) -> "ShouldQueue":
        """Set the delay for the job."""
        self.delay = seconds
        return self

    def tries(self, attempts: int) -> "ShouldQueue":
        """Set the maximum number of attempts."""
        self.max_attempts = attempts
        return self

    def timeout_after(self, seconds: int) -> "ShouldQueue":
        """Set the timeout for the job."""
        self.timeout = seconds
        return self

    def chain(self, *jobs: "Job") -> "ShouldQueue":
        """Chain jobs together."""
        self.chained_jobs.extend(jobs)
        return self


class Dispatchable:
    """Mixin to provide dispatch functionality to jobs."""

    def dispatch(self, *args, **kwargs) -> "Job":
        """Dispatch the job to the queue."""
        from laravelpy_queue.manager import get_queue_manager
        manager = get_queue_manager()
        return manager.push(self, *args, **kwargs)

    def dispatch_sync(self, *args, **kwargs) -> Any:
        """Dispatch the job synchronously."""
        from laravelpy_queue.manager import get_queue_manager
        manager = get_queue_manager()
        return manager.push_sync(self, *args, **kwargs)

    def dispatch_after(self, seconds: int, *args, **kwargs) -> "Job":
        """Dispatch the job after a delay."""
        self.delay(seconds)
        return self.dispatch(*args, **kwargs)