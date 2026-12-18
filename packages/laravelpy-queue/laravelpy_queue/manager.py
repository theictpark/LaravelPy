"""Queue manager for managing multiple queue connections."""

import threading
from typing import Any, Dict, List, Optional, Callable, Union
from functools import wraps

from laravelpy_queue.connection import (
    ConnectionInterface,
    SyncConnection,
    DatabaseConnection,
    RedisConnection,
)
from laravelpy_queue.job import Job, JobStatus
from laravelpy_queue.worker import Worker, WorkerOptions, FailedJobProvider


# Global queue manager instance
_queue_manager_instance: Optional["QueueManager"] = None
_queue_manager_lock = threading.Lock()


def get_queue_manager() -> "QueueManager":
    """Get the global queue manager instance."""
    global _queue_manager_instance
    with _queue_manager_lock:
        if _queue_manager_instance is None:
            _queue_manager_instance = QueueManager()
        return _queue_manager_instance


def set_queue_manager(manager: "QueueManager") -> None:
    """Set the global queue manager instance."""
    global _queue_manager_instance
    with _queue_manager_lock:
        _queue_manager_instance = manager


class QueueManager:
    """Queue manager for managing multiple queue connections."""

    def __init__(self, app=None):
        self._app = app
        self._connections: Dict[str, ConnectionInterface] = {}
        self._config: Dict[str, Dict[str, Any]] = {}
        self._default_connection: Optional[str] = None
        self._job_resolver: Optional[Callable] = None
        self._failed_job_provider = None

    def set_config(self, config: Dict[str, Any]) -> None:
        """Set the queue configuration."""
        self._config = config.get("connections", {})
        self._default_connection = config.get("default", "sync")
        self._failed_job_provider = config.get("failed_job_provider")

        # Create failed job provider if configured
        if self._failed_job_provider == "database":
            from laravelpy_queue.worker import FailedJobProvider
            self._failed_job_provider = FailedJobProvider()

    def get_config(self) -> Dict[str, Any]:
        """Get the queue configuration."""
        return {
            "default": self._default_connection,
            "connections": self._config,
        }

    def connection(self, name: Optional[str] = None) -> ConnectionInterface:
        """Get a queue connection by name."""
        name = name or self._default_connection or "sync"

        if name in self._connections:
            return self._connections[name]

        # Default to sync connection if not configured
        if name not in self._config:
            if name == "sync":
                connection = SyncConnection()
                self._connections[name] = connection
                return connection
            raise ValueError(f"Queue connection '{name}' not configured")

        conn_config = self._config[name]
        driver = conn_config.get("driver", "sync")

        connection = self._create_connection(driver, conn_config)
        self._connections[name] = connection
        return connection

    def _create_connection(self, driver: str, config: Dict[str, Any]) -> ConnectionInterface:
        """Create a connection instance based on driver."""
        if driver == "sync":
            return SyncConnection()
        elif driver == "database":
            connection = config.get("connection")
            if connection is None and self._app:
                connection = self._app.make("db")
            return DatabaseConnection(
                connection,
                config.get("table", "jobs"),
                config.get("queue", "default"),
            )
        elif driver == "redis":
            redis_client = config.get("client")
            if redis_client is None and self._app:
                redis_client = self._app.make("redis")
            return RedisConnection(
                redis_client,
                config.get("queue", "default"),
                config.get("prefix", "queue:"),
            )
        else:
            raise ValueError(f"Unsupported queue driver: {driver}")

    def push(self, job: Union[Job, str], *args, **kwargs) -> str:
        """Push a job onto the queue."""
        if isinstance(job, str):
            # Job class name - resolve to job instance
            if self._job_resolver:
                job_instance = self._job_resolver(job)
            else:
                raise ValueError(f"Cannot resolve job class '{job}' without job resolver")
        else:
            job_instance = job

        # Handle chained jobs
        if job_instance.chained_jobs:
            return self._push_chain(job_instance)

        connection = self.connection(job_instance.connection)
        payload = job_instance.to_dict()
        return connection.push(job_instance, payload)

    def _push_chain(self, job: Job) -> str:
        """Push a chain of jobs."""
        first_job = job.chained_jobs[0] if job.chained_jobs else job
        connection = self.connection(first_job.connection)

        # Push all jobs in chain
        for chained_job in job.chained_jobs:
            chained_job.batch_id = job.batch_id
            connection.push(chained_job, chained_job.to_dict())

        # Push the main job last
        return connection.push(job, job.to_dict())

    def push_raw(self, payload: str, queue: Optional[str] = None, connection: Optional[str] = None) -> str:
        """Push a raw payload onto the queue."""
        conn = self.connection(connection)
        return conn.push_raw(payload, queue)

    def push_sync(self, job: Union[Job, str], *args, **kwargs) -> Any:
        """Push a job and execute it synchronously."""
        if isinstance(job, str):
            if self._job_resolver:
                job_instance = self._job_resolver(job)
            else:
                raise ValueError(f"Cannot resolve job class '{job}' without job resolver")
        else:
            job_instance = job

        # Execute the job directly
        try:
            result = job_instance.handle()
            return result
        except Exception as e:
            job_instance.fail(e)
            job_instance.failed(e)
            raise

    def later(self, delay: int, job: Union[Job, str], *args, **kwargs) -> str:
        """Push a job onto the queue after a delay."""
        if isinstance(job, Job):
            job.delay = delay
        return self.push(job, *args, **kwargs)

    def bulk(self, jobs: List[Union[Job, str]], *args, **kwargs) -> List[str]:
        """Push multiple jobs onto the queue."""
        return [self.push(job, *args, **kwargs) for job in jobs]

    def set_job_resolver(self, resolver: Callable) -> None:
        """Set the job resolver for class-based job dispatching."""
        self._job_resolver = resolver

    def worker(
        self,
        connection: Optional[str] = None,
        queue: Optional[str] = None,
        options: Optional[WorkerOptions] = None,
    ) -> Worker:
        """Create a worker instance."""
        conn = self.connection(connection)
        worker = Worker(conn, queue, options)

        # Set failed job provider if configured
        if self._failed_job_provider:
            # Pass connection to failed job provider for retry support
            if hasattr(self._failed_job_provider, 'set_connection'):
                self._failed_job_provider.set_connection(conn)
            worker.set_failed_job_provider(self._failed_job_provider)

        return worker

    def get_default_connection(self) -> str:
        """Get the default queue connection."""
        return self._default_connection or "sync"

    def set_default_connection(self, name: str) -> None:
        """Set the default queue connection."""
        self._default_connection = name

    def fail(self, job: Job, exception: Exception) -> None:
        """Handle a failed job."""
        job.fail(exception)
        if self._failed_job_provider:
            self._failed_job_provider.log(job, exception)

    def retry(self, job_id: str, connection: Optional[str] = None) -> bool:
        """Retry a failed job."""
        conn = self.connection(connection)
        job = conn.get_job(job_id)
        if job:
            job.attempts = 0
            job.status = JobStatus.PENDING
            job.exception = None
            job.traceback = None
            conn.release(job)
            return True
        return False

    def get_failed_jobs(self, connection: Optional[str] = None) -> List[Job]:
        """Get failed jobs."""
        if self._failed_job_provider:
            return self._failed_job_provider.all()
        return []

    def forget_failed_job(self, job_id: str) -> bool:
        """Forget a failed job."""
        if self._failed_job_provider:
            return self._failed_job_provider.forget(job_id)
        return False

    def flush_failed_jobs(self) -> bool:
        """Flush all failed jobs."""
        if self._failed_job_provider:
            return self._failed_job_provider.flush()
        return False

    def __getattr__(self, name: str) -> Any:
        """Proxy unknown methods to the default connection."""
        return getattr(self.connection(), name)


# Import JobStatus for use in manager
from laravelpy_queue.job import JobStatus