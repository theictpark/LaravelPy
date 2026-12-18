"""Tests for Queue Worker."""

import pytest
import time
import threading
from unittest.mock import MagicMock, patch

from laravelpy_queue.connection import SyncConnection
from laravelpy_queue.job import Job, JobStatus
from laravelpy_queue.worker import (
    Worker,
    WorkerOptions,
    FailedJobProvider,
    JobMiddleware,
    QueueMonitor,
    get_queue_monitor,
    QueueEvent,
    WorkerStatus,
)


class TestWorkerOptions:
    """Test WorkerOptions."""

    def test_default_options(self):
        """Test default worker options."""
        options = WorkerOptions()

        assert options.sleep == 3
        assert options.timeout == 60
        assert options.max_jobs is None
        assert options.max_time is None
        assert options.memory == 128
        assert options.queue is None
        assert options.connection is None
        assert options.delay == 0
        assert options.force is False
        assert options.stop_when_empty is False
        assert options.max_exceptions == 10

    def test_custom_options(self):
        """Test custom worker options."""
        options = WorkerOptions(
            sleep=5,
            timeout=120,
            max_jobs=100,
            max_time=3600,
            memory=256,
            queue="high",
            connection="redis",
            delay=10,
            force=True,
            stop_when_empty=True,
            max_exceptions=5,
        )

        assert options.sleep == 5
        assert options.timeout == 120
        assert options.max_jobs == 100
        assert options.max_time == 3600
        assert options.memory == 256
        assert options.queue == "high"
        assert options.connection == "redis"
        assert options.delay == 10
        assert options.force is True
        assert options.stop_when_empty is True
        assert options.max_exceptions == 5


class TestFailedJobProvider:
    """Test FailedJobProvider."""

    @pytest.fixture
    def provider(self):
        return FailedJobProvider()

    def test_log_failed_job(self, provider):
        """Test logging a failed job."""
        job = Job(payload={"data": "test"}, id="job-123")
        exception = ValueError("Test error")

        provider.log(job, exception)

        failed_jobs = provider.all()
        assert len(failed_jobs) == 1
        # The restored job will have a new ID from the payload
        assert failed_jobs[0].payload == {"data": "test"}
        assert failed_jobs[0].exception == "Test error"

    def test_forget_failed_job(self, provider):
        """Test forgetting a failed job."""
        job = Job(payload={"data": "test"}, id="job-123")
        provider.log(job, ValueError("Error"))

        assert len(provider.all()) == 1

        result = provider.forget("job-123")
        assert result is True
        assert len(provider.all()) == 0

    def test_forget_nonexistent_job(self, provider):
        """Test forgetting nonexistent job."""
        result = provider.forget("nonexistent")
        assert result is False

    def test_flush_failed_jobs(self, provider):
        """Test flushing all failed jobs."""
        job1 = Job(payload={"data": "test1"}, id="job-1")
        job2 = Job(payload={"data": "test2"}, id="job-2")

        provider.log(job1, ValueError("Error 1"))
        provider.log(job2, ValueError("Error 2"))

        assert len(provider.all()) == 2

        result = provider.flush()
        assert result is True
        assert len(provider.all()) == 0

    def test_get_failed_job(self, provider):
        """Test getting a specific failed job."""
        job = Job(payload={"data": "test"}, id="job-123")
        provider.log(job, ValueError("Test error"))

        failed = provider.get("job-123")
        assert failed is not None
        assert failed["id"] == "job-123"
        assert failed["exception"] == "Test error"

    def test_retry_failed_job(self, provider):
        """Test retrying a failed job."""
        job = Job(payload={"data": "test"}, id="job-123")
        provider.log(job, ValueError("Test error"))

        assert len(provider.all()) == 1

        result = provider.retry("job-123")
        assert result is True
        assert len(provider.all()) == 0


class TestJobMiddleware:
    """Test JobMiddleware."""

    def test_base_middleware(self):
        """Test base middleware does nothing."""
        middleware = JobMiddleware()
        job = Job(payload={"data": "test"})

        result = middleware.handle(job, lambda j: "executed")

        assert result == "executed"

    def test_custom_middleware(self):
        """Test custom middleware."""
        class CustomMiddleware(JobMiddleware):
            def handle(self, job, next):
                job.payload["middleware"] = "applied"
                return next(job)

        middleware = CustomMiddleware()
        job = Job(payload={"data": "test"})

        result = middleware.handle(job, lambda j: "executed")

        assert result == "executed"
        assert job.payload.get("middleware") == "applied"


class TestQueueMonitor:
    """Test QueueMonitor."""

    @pytest.fixture
    def monitor(self):
        return QueueMonitor()

    def test_listen_and_fire(self, monitor):
        """Test event listening and firing."""
        events = []

        def listener(*args, **kwargs):
            events.append((args, kwargs))

        monitor.listen(QueueEvent.JOB_PROCESSED, listener)
        monitor.fire(QueueEvent.JOB_PROCESSED, "job-123", result="success")

        assert len(events) == 1
        assert events[0][0] == ("job-123",)
        assert events[0][1] == {"result": "success"}

    def test_record_job_processed(self, monitor):
        """Test recording processed job."""
        monitor.record_job_processed(0.5)
        monitor.record_job_processed(1.0)

        metrics = monitor.get_metrics()
        assert metrics["jobs_processed"] == 2
        assert metrics["total_processing_time"] == 1.5
        assert metrics["avg_processing_time"] == 0.75

    def test_record_job_failed(self, monitor):
        """Test recording failed job."""
        monitor.record_job_failed()

        metrics = monitor.get_metrics()
        assert metrics["jobs_failed"] == 1

    def test_record_job_retried(self, monitor):
        """Test recording retried job."""
        monitor.record_job_retried()

        metrics = monitor.get_metrics()
        assert metrics["jobs_retried"] == 1

    def test_get_metrics_empty(self, monitor):
        """Test metrics when no jobs processed."""
        metrics = monitor.get_metrics()
        assert metrics["jobs_processed"] == 0
        assert metrics["jobs_failed"] == 0
        assert metrics["jobs_retried"] == 0
        assert metrics["total_processing_time"] == 0.0
        assert metrics["avg_processing_time"] == 0.0


class TestWorker:
    """Test Worker."""

    @pytest.fixture
    def connection(self):
        return SyncConnection()

    @pytest.fixture
    def worker(self, connection):
        options = WorkerOptions(sleep=0.1, max_jobs=5, timeout=10)
        return Worker(connection, "default", options)

    def test_worker_creation(self, worker):
        """Test worker creation."""
        assert worker._queue == "default"
        assert worker._options.sleep == 0.1
        assert worker._options.max_jobs == 5
        from laravelpy_queue.worker import WorkerStatus
        assert worker.get_status() == WorkerStatus.STOPPED

    def test_worker_status(self, worker):
        """Test worker status methods."""
        assert not worker.is_running()
        assert not worker.is_paused()

    def test_worker_run_stops_when_empty(self, connection):
        """Test worker stops when queue empty with stop_when_empty."""
        options = WorkerOptions(sleep=0.1, stop_when_empty=True)
        worker = Worker(connection, "default", options)

        # Run in background thread
        thread = threading.Thread(target=worker.run)
        thread.start()
        thread.join(timeout=2)

        assert not worker.is_running()

    def test_worker_processes_jobs(self, worker, connection):
        """Test worker processes jobs."""
        job1 = Job(payload={"data": 1})
        job2 = Job(payload={"data": 2})

        connection.push(job1, job1.to_dict())
        connection.push(job2, job2.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=2, stop_when_empty=True)
        worker = Worker(connection, "default", options)

        thread = threading.Thread(target=worker.run)
        thread.start()
        thread.join(timeout=5)

        assert worker.get_jobs_processed() == 2
        assert connection.size("default") == 0

    def test_worker_job_failure_retry(self, worker, connection):
        """Test worker retries failed jobs."""
        class FailingJob(Job):
            def handle(self):
                if self.attempts < 2:
                    raise ValueError("Temporary failure")
                return "success"

        job = FailingJob(payload={"data": "test"}, max_attempts=3)
        connection.push(job, job.to_dict())

        # Disable backoff for test - use synchronous processing
        options = WorkerOptions(sleep=0.01, max_jobs=2, timeout=30, delay=0, stop_when_empty=True)
        worker = Worker(connection, "default", options)

        # Override backoff to return 0 for testing
        worker._calculate_backoff = lambda attempt: 0

        # Process the job synchronously by calling run in same thread
        # This avoids timing issues with thread synchronization
        worker.run()

        # Job should have been retried and eventually succeeded
        # It fails once (attempt 1), then succeeds (attempt 2)
        assert worker.get_jobs_processed() == 2
        assert worker.get_exceptions_count() >= 1

    def test_worker_permanent_failure(self, worker, connection):
        """Test worker handles permanent job failure."""
        class AlwaysFailingJob(Job):
            def handle(self):
                raise ValueError("Permanent failure")

        job = AlwaysFailingJob(payload={"data": "test"}, max_attempts=2)
        connection.push(job, job.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=2, timeout=10, stop_when_empty=True)
        worker = Worker(connection, "default", options)

        provider = FailedJobProvider(connection=connection)
        worker.set_failed_job_provider(provider)

        worker.run()

        # Job should be in failed jobs (attempt 1 fails, attempt 2 fails, then permanent)
        failed_jobs = provider.all()
        assert len(failed_jobs) == 1
        assert failed_jobs[0].exception == "Permanent failure"

    def test_worker_stop(self, worker, connection):
        """Test stopping worker."""
        # Add many jobs
        for i in range(100):
            job = Job(payload={"data": i})
            connection.push(job, job.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=1000)
        worker = Worker(connection, "default", options)

        thread = threading.Thread(target=worker.run)
        thread.start()

        time.sleep(0.2)  # Let it process some jobs
        worker.stop(graceful=True)
        thread.join(timeout=2)

        assert not worker.is_running()
        assert worker.get_jobs_processed() > 0

    def test_worker_pause_resume(self, worker, connection):
        """Test pausing and resuming worker."""
        # Just test that pause/resume methods work and status changes
        assert not worker.is_paused()
        assert not worker.is_running()

        worker.pause()
        assert worker.is_paused()
        assert worker.get_status() == WorkerStatus.PAUSED

        worker.resume()
        assert not worker.is_paused()
        assert worker.get_status() == WorkerStatus.RUNNING

        # Note: stop() with graceful=True doesn't immediately change status
        # The status changes to STOPPED in the finally block of run()
        worker.stop()
        # Just verify stop was called without error

    def test_worker_before_after_callbacks(self, worker, connection):
        """Test before and after job callbacks."""
        before_jobs = []
        after_jobs = []

        def before_callback(job):
            before_jobs.append(job.id)

        def after_callback(job, result):
            after_jobs.append((job.id, result))

        worker.before_job(before_callback)
        worker.after_job(after_callback)

        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=1, stop_when_empty=True)
        worker = Worker(connection, "default", options)
        worker.before_job(before_callback)
        worker.after_job(after_callback)

        thread = threading.Thread(target=worker.run)
        thread.start()
        thread.join(timeout=5)

        assert len(before_jobs) == 1
        assert len(after_jobs) == 1
        assert after_jobs[0][1] is None  # Job.handle() returns None by default

    def test_worker_middleware(self, worker, connection):
        """Test job middleware."""
        class TestMiddleware(JobMiddleware):
            def __init__(self):
                self.called = False

            def handle(self, job, next):
                self.called = True
                job.payload["middleware"] = True
                return next(job)

        middleware = TestMiddleware()
        worker.add_middleware(middleware)

        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=1, stop_when_empty=True)
        worker = Worker(connection, "default", options)
        worker.add_middleware(middleware)

        thread = threading.Thread(target=worker.run)
        thread.start()
        thread.join(timeout=5)

        assert middleware.called

    def test_worker_timeout(self, connection):
        """Test worker job timeout."""
        class SlowJob(Job):
            def handle(self):
                time.sleep(2)
                return "done"

        job = SlowJob(payload={"data": "test"}, timeout=1)
        connection.push(job, job.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=1, timeout=1, stop_when_empty=True)
        worker = Worker(connection, "default", options)

        thread = threading.Thread(target=worker.run)
        thread.start()
        thread.join(timeout=5)

        # Job should have failed due to timeout
        assert worker.get_exceptions_count() >= 1


class TestWorkerWithFailedJobProvider:
    """Test Worker with FailedJobProvider."""

    @pytest.fixture
    def connection(self):
        return SyncConnection()

    def test_failed_job_logged_to_provider(self, connection):
        """Test failed jobs are logged to provider."""
        class FailingJob(Job):
            def handle(self):
                raise ValueError("Job failed")

        job = FailingJob(payload={"data": "test"}, max_attempts=1)
        connection.push(job, job.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=1, timeout=10, stop_when_empty=True)
        worker = Worker(connection, "default", options)

        provider = FailedJobProvider()
        worker.set_failed_job_provider(provider)

        thread = threading.Thread(target=worker.run)
        thread.start()
        thread.join(timeout=5)

        failed_jobs = provider.all()
        assert len(failed_jobs) == 1
        assert failed_jobs[0].exception == "Job failed"

    def test_retry_via_provider(self, connection):
        """Test retrying failed job via provider."""
        class FailingJob(Job):
            def handle(self):
                raise ValueError("Job failed")

        job = FailingJob(payload={"data": "test"}, id="job-retry", max_attempts=1)
        connection.push(job, job.to_dict())

        options = WorkerOptions(sleep=0.1, max_jobs=1, timeout=10, stop_when_empty=True)
        worker = Worker(connection, "default", options)

        provider = FailedJobProvider(connection=connection)
        worker.set_failed_job_provider(provider)

        thread = threading.Thread(target=worker.run)
        thread.start()
        thread.join(timeout=5)

        # Retry the job
        provider.retry("job-retry")

        # Job should be back in queue
        assert connection.size("default") == 1


class TestGlobalMonitor:
    """Test global queue monitor."""

    def test_get_queue_monitor(self):
        """Test getting global monitor."""
        monitor1 = get_queue_monitor()
        monitor2 = get_queue_monitor()

        assert monitor1 is monitor2
        assert isinstance(monitor1, QueueMonitor)