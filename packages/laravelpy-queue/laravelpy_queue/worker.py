"""Queue worker for processing jobs."""

import signal
import time
import threading
import traceback
import logging
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

from laravelpy_queue.connection import ConnectionInterface
from laravelpy_queue.job import Job, JobStatus


logger = logging.getLogger(__name__)


class WorkerStatus(Enum):
    """Worker status enumeration."""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


@dataclass
class WorkerOptions:
    """Worker configuration options."""
    sleep: int = 3  # Seconds to sleep when queue is empty
    timeout: int = 60  # Job timeout in seconds
    max_jobs: Optional[int] = None  # Max jobs to process before exiting (None = unlimited)
    max_time: Optional[int] = None  # Max time to run in seconds (None = unlimited)
    memory: int = 128  # Memory limit in MB
    queue: Optional[str] = None  # Specific queue to listen to
    connection: Optional[str] = None  # Connection name
    delay: int = 0  # Delay failed jobs (seconds)
    force: bool = False  # Force kill even if job is running
    stop_when_empty: bool = False  # Stop when queue is empty
    max_exceptions: int = 10  # Max exceptions before stopping


class FailedJobProvider:
    """Provider for failed job storage."""

    def __init__(self, connection: Optional[ConnectionInterface] = None):
        self._failed_jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._connection = connection

    def set_connection(self, connection: ConnectionInterface) -> None:
        """Set the queue connection for retrying jobs."""
        self._connection = connection

    def log(self, job: Job, exception: Exception) -> None:
        """Log a failed job."""
        with self._lock:
            self._failed_jobs[job.id] = {
                "id": job.id,
                "connection": job.connection,
                "queue": job.queue,
                "payload": job.to_dict(),  # Store full job dict
                "exception": str(exception),
                "traceback": traceback.format_exc(),
                "failed_at": time.time(),
            }

    def all(self) -> List[Job]:
        """Get all failed jobs."""
        with self._lock:
            jobs = []
            for job_data in self._failed_jobs.values():
                job = Job.from_dict(job_data["payload"])
                job.exception = job_data["exception"]
                job.traceback = job_data["traceback"]
                jobs.append(job)
            return jobs

    def forget(self, job_id: str) -> bool:
        """Forget a failed job."""
        with self._lock:
            if job_id in self._failed_jobs:
                del self._failed_jobs[job_id]
                return True
            return False

    def flush(self) -> bool:
        """Flush all failed jobs."""
        with self._lock:
            self._failed_jobs.clear()
            return True

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get a failed job by ID."""
        with self._lock:
            return self._failed_jobs.get(job_id)

    def retry(self, job_id: str) -> bool:
        """Retry a failed job."""
        with self._lock:
            if job_id in self._failed_jobs:
                job_data = self._failed_jobs[job_id]
                # Reset job for retry
                payload = job_data["payload"]
                payload["attempts"] = 0
                payload["status"] = "pending"
                payload["exception"] = None
                payload["traceback"] = None

                # Push back to queue if connection available
                if self._connection:
                    job = Job.from_dict(payload)
                    self._connection.push(job, payload)

                del self._failed_jobs[job_id]
                return True
            return False


class JobMiddleware:
    """Base class for job middleware."""

    def handle(self, job: Job, next: Callable) -> Any:
        """Handle the job."""
        return next(job)


class Worker:
    """Queue worker for processing jobs."""

    def __init__(
        self,
        connection: ConnectionInterface,
        queue: Optional[str] = None,
        options: Optional[WorkerOptions] = None,
    ):
        self._connection = connection
        self._queue = queue or "default"
        self._options = options or WorkerOptions()
        self._status = WorkerStatus.STOPPED
        self._jobs_processed = 0
        self._exceptions_count = 0
        self._start_time: Optional[float] = None
        self._lock = threading.Lock()
        self._should_stop = False
        self._should_pause = False
        self._middleware: List[JobMiddleware] = []
        self._before_job_callbacks: List[Callable[[Job], None]] = []
        self._after_job_callbacks: List[Callable[[Job, Any], None]] = []
        self._failed_job_provider: Optional[FailedJobProvider] = None

        # Signal handling for graceful shutdown
        self._setup_signals()

    def _setup_signals(self) -> None:
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down gracefully...")
            self.stop(graceful=True)

        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)

    def add_middleware(self, middleware: JobMiddleware) -> "Worker":
        """Add job middleware."""
        self._middleware.append(middleware)
        return self

    def before_job(self, callback: Callable[[Job], None]) -> "Worker":
        """Register a callback to run before each job."""
        self._before_job_callbacks.append(callback)
        return self

    def after_job(self, callback: Callable[[Job, Any], None]) -> "Worker":
        """Register a callback to run after each job."""
        self._after_job_callbacks.append(callback)
        return self

    def set_failed_job_provider(self, provider: FailedJobProvider) -> "Worker":
        """Set the failed job provider."""
        self._failed_job_provider = provider
        return self

    def run(self) -> None:
        """Run the worker."""
        with self._lock:
            if self._status == WorkerStatus.RUNNING:
                return
            self._status = WorkerStatus.RUNNING
            self._should_stop = False
            self._start_time = time.time()
            self._jobs_processed = 0
            self._exceptions_count = 0

        logger.info(f"Worker started on queue: {self._queue}")

        try:
            while self._should_continue():
                if self._should_pause:
                    time.sleep(1)
                    continue

                job = self._get_next_job()

                if job is None:
                    if self._options.stop_when_empty:
                        logger.info("Queue is empty, stopping worker")
                        break
                    logger.debug(f"Queue empty, sleeping for {self._options.sleep}s")
                    time.sleep(self._options.sleep)
                    continue

                self._process_job(job)

        except Exception as e:
            logger.error(f"Worker error: {e}")
            self._exceptions_count += 1
        finally:
            with self._lock:
                self._status = WorkerStatus.STOPPED
            logger.info(f"Worker stopped. Jobs processed: {self._jobs_processed}")

    def _should_continue(self) -> bool:
        """Check if worker should continue running."""
        if self._should_stop:
            return False

        if self._options.max_jobs and self._jobs_processed >= self._options.max_jobs:
            logger.info(f"Max jobs ({self._options.max_jobs}) reached")
            return False

        if self._options.max_time and self._start_time:
            elapsed = time.time() - self._start_time
            if elapsed >= self._options.max_time:
                logger.info(f"Max time ({self._options.max_time}s) reached")
                return False

        if self._exceptions_count >= self._options.max_exceptions:
            logger.error(f"Max exceptions ({self._options.max_exceptions}) reached")
            return False

        return True

    def _get_next_job(self) -> Optional[Job]:
        """Get the next job from the queue."""
        return self._connection.pop(self._queue)

    def _process_job(self, job: Job) -> None:
        """Process a single job."""
        logger.info(f"Processing job {job.id} ({job.job_class})")

        # Run before job callbacks
        for callback in self._before_job_callbacks:
            try:
                callback(job)
            except Exception as e:
                logger.error(f"Before job callback error: {e}")

        # Execute with middleware
        result = self._execute_with_middleware(job)

        # Run after job callbacks
        for callback in self._after_job_callbacks:
            try:
                callback(job, result)
            except Exception as e:
                logger.error(f"After job callback error: {e}")

        with self._lock:
            self._jobs_processed += 1

    def _execute_with_middleware(self, job: Job) -> Any:
        """Execute job with middleware chain."""
        def execute_job(j: Job) -> Any:
            return self._execute_job(j)

        # Build middleware chain
        chain = execute_job
        for middleware in reversed(self._middleware):
            next_chain = chain
            chain = lambda j, m=middleware, n=next_chain: m.handle(j, n)

        return chain(job)

    def _execute_job(self, job: Job) -> Any:
        """Execute the job."""
        job.status = JobStatus.PROCESSING
        # Connection.pop() already increments attempts

        try:
            # Set up timeout handling
            result = self._run_with_timeout(job)

            job.status = JobStatus.COMPLETED
            self._connection.delete(job)
            logger.info(f"Job {job.id} completed successfully")
            return result

        except Exception as e:
            return self._handle_job_failure(job, e)

    def _run_with_timeout(self, job: Job) -> Any:
        """Run job with timeout."""
        timeout = job.timeout or self._options.timeout

        # Simple timeout implementation using threading
        result_container = [None]
        exception_container = [None]

        def target():
            try:
                result_container[0] = job.handle()
            except Exception as e:
                exception_container[0] = e

        thread = threading.Thread(target=target)
        thread.daemon = True
        thread.start()
        thread.join(timeout=timeout)

        if thread.is_alive():
            # Timeout occurred
            raise TimeoutError(f"Job {job.id} timed out after {timeout} seconds")

        if exception_container[0]:
            raise exception_container[0]

        return result_container[0]

    def _handle_job_failure(self, job: Job, exception: Exception) -> None:
        """Handle job failure."""
        logger.error(f"Job {job.id} failed: {exception}")
        logger.debug(traceback.format_exc())

        job.fail(exception)

        # Increment exception count for any failure
        with self._lock:
            self._exceptions_count += 1

        # Check if we should retry
        if job.attempts < job.max_attempts:
            logger.info(f"Job {job.id} will be retried (attempt {job.attempts}/{job.max_attempts})")
            job.status = JobStatus.RETRYING
            job.delay = self._calculate_backoff(job.attempts)
            self._connection.release(job, job.delay)
        else:
            logger.error(f"Job {job.id} failed permanently after {job.attempts} attempts")
            job.status = JobStatus.FAILED

            # Log to failed job provider
            if self._failed_job_provider:
                self._failed_job_provider.log(job, exception)

            # Call job's failed method
            try:
                job.failed(exception)
            except Exception as e:
                logger.error(f"Job failed() callback error: {e}")

            # Delete from queue
            self._connection.delete(job)

        self._exceptions_count += 1

    def _calculate_backoff(self, attempt: int) -> int:
        """Calculate exponential backoff delay."""
        # Base delay of 1 second, exponential backoff with cap at 1 hour
        base_delay = 1
        max_delay = 3600  # 1 hour
        delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
        return delay

    def stop(self, graceful: bool = True) -> None:
        """Stop the worker."""
        logger.info("Stopping worker...")
        with self._lock:
            self._should_stop = True
            if not graceful:
                self._status = WorkerStatus.STOPPED

    def pause(self) -> None:
        """Pause the worker."""
        logger.info("Pausing worker...")
        with self._lock:
            self._should_pause = True
            self._status = WorkerStatus.PAUSED

    def resume(self) -> None:
        """Resume the worker."""
        logger.info("Resuming worker...")
        with self._lock:
            self._should_pause = False
            self._status = WorkerStatus.RUNNING

    def is_running(self) -> bool:
        """Check if worker is running."""
        with self._lock:
            return self._status == WorkerStatus.RUNNING

    def is_paused(self) -> bool:
        """Check if worker is paused."""
        with self._lock:
            return self._status == WorkerStatus.PAUSED

    def get_status(self) -> WorkerStatus:
        """Get worker status."""
        with self._lock:
            return self._status

    def get_jobs_processed(self) -> int:
        """Get number of jobs processed."""
        with self._lock:
            return self._jobs_processed

    def get_exceptions_count(self) -> int:
        """Get number of exceptions."""
        with self._lock:
            return self._exceptions_count

    def get_uptime(self) -> float:
        """Get worker uptime in seconds."""
        with self._lock:
            if self._start_time:
                return time.time() - self._start_time
            return 0.0


class QueueEvent:
    """Queue event types."""
    JOB_PROCESSING = "job.processing"
    JOB_PROCESSED = "job.processed"
    JOB_FAILED = "job.failed"
    JOB_EXCEPTION = "job.exception"
    WORKER_STARTING = "worker.starting"
    WORKER_STOPPING = "worker.stopping"


class QueueMonitor:
    """Monitor for queue events and metrics."""

    def __init__(self):
        self._listeners: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()
        self._metrics: Dict[str, Any] = {
            "jobs_processed": 0,
            "jobs_failed": 0,
            "jobs_retried": 0,
            "total_processing_time": 0.0,
        }

    def listen(self, event: str, callback: Callable) -> None:
        """Add an event listener."""
        with self._lock:
            if event not in self._listeners:
                self._listeners[event] = []
            self._listeners[event].append(callback)

    def fire(self, event: str, *args, **kwargs) -> None:
        """Fire an event to all listeners."""
        with self._lock:
            if event in self._listeners:
                for callback in self._listeners[event]:
                    try:
                        callback(*args, **kwargs)
                    except Exception as e:
                        logger.error(f"Event listener error: {e}")

    def record_job_processed(self, processing_time: float) -> None:
        """Record a processed job."""
        with self._lock:
            self._metrics["jobs_processed"] += 1
            self._metrics["total_processing_time"] += processing_time

    def record_job_failed(self) -> None:
        """Record a failed job."""
        with self._lock:
            self._metrics["jobs_failed"] += 1

    def record_job_retried(self) -> None:
        """Record a retried job."""
        with self._lock:
            self._metrics["jobs_retried"] += 1

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        with self._lock:
            metrics = self._metrics.copy()
            if metrics["jobs_processed"] > 0:
                metrics["avg_processing_time"] = (
                    metrics["total_processing_time"] / metrics["jobs_processed"]
                )
            else:
                metrics["avg_processing_time"] = 0.0
            return metrics


# Global monitor instance
_global_monitor: Optional[QueueMonitor] = None
_monitor_lock = threading.Lock()


def get_queue_monitor() -> QueueMonitor:
    """Get the global queue monitor instance."""
    global _global_monitor
    with _monitor_lock:
        if _global_monitor is None:
            _global_monitor = QueueMonitor()
        return _global_monitor