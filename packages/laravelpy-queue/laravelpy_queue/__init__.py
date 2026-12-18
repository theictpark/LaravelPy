"""laravelpy-queue: Queue manager with jobs, workers, and connections."""

from laravelpy_queue.manager import QueueManager
from laravelpy_queue.job import Job, ShouldQueue, Dispatchable, JobStatus
from laravelpy_queue.worker import Worker, WorkerOptions, FailedJobProvider, JobMiddleware, QueueMonitor, get_queue_monitor, QueueEvent
from laravelpy_queue.connection import ConnectionInterface, SyncConnection, DatabaseConnection, RedisConnection

__all__ = [
    "QueueManager",
    "Job",
    "ShouldQueue",
    "Dispatchable",
    "JobStatus",
    "Worker",
    "WorkerOptions",
    "FailedJobProvider",
    "JobMiddleware",
    "QueueMonitor",
    "get_queue_monitor",
    "QueueEvent",
    "ConnectionInterface",
    "SyncConnection",
    "DatabaseConnection",
    "RedisConnection",
]

__version__ = "0.1.0"