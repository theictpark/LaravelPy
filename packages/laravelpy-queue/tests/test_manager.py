"""Tests for QueueManager."""

import pytest
from unittest.mock import MagicMock, patch

from laravelpy_queue.manager import QueueManager, get_queue_manager, set_queue_manager
from laravelpy_queue.job import Job, JobStatus, ShouldQueue, Dispatchable
from laravelpy_queue.connection import SyncConnection
from laravelpy_queue.worker import Worker, WorkerOptions, FailedJobProvider


class TestQueueManager:
    """Test QueueManager."""

    @pytest.fixture
    def manager(self):
        """Create a fresh QueueManager for each test."""
        manager = QueueManager()
        yield manager

    def test_default_connection(self, manager):
        """Test default connection is sync."""
        assert manager.get_default_connection() == "sync"

    def test_connection_creation(self, manager):
        """Test creating a connection."""
        conn = manager.connection("sync")
        assert isinstance(conn, SyncConnection)

    def test_connection_caching(self, manager):
        """Test connections are cached."""
        conn1 = manager.connection("sync")
        conn2 = manager.connection("sync")
        assert conn1 is conn2

    def test_set_config(self, manager):
        """Test setting configuration."""
        config = {
            "default": "sync",
            "connections": {
                "sync": {"driver": "sync"},
                "redis": {"driver": "redis", "queue": "default"},
            },
        }
        manager.set_config(config)

        assert manager.get_default_connection() == "sync"
        assert "redis" in manager.get_config()["connections"]

    def test_push_job(self, manager):
        """Test pushing a job."""
        job = Job(payload={"data": "test"}, queue="default")
        job_id = manager.push(job)

        assert job_id == job.id

        # Verify job was pushed
        conn = manager.connection("sync")
        assert conn.size("default") == 1

    def test_push_raw(self, manager):
        """Test pushing raw payload."""
        job_id = manager.push_raw('{"raw": "data"}', "test_queue")

        conn = manager.connection("sync")
        assert conn.size("test_queue") == 1

    def test_push_sync(self, manager):
        """Test pushing and executing synchronously."""
        class TestJob(Job):
            def handle(self):
                return "executed"

        job = TestJob(payload={"data": "test"})
        result = manager.push_sync(job)

        assert result == "executed"

    def test_later(self, manager):
        """Test delayed job dispatch."""
        job = Job(payload={"data": "test"}, queue="default")
        job_id = manager.later(60, job)

        assert job_id == job.id
        assert job.delay == 60

    def test_bulk(self, manager):
        """Test pushing multiple jobs."""
        jobs = [
            Job(payload={"data": i}, queue="default")
            for i in range(5)
        ]

        job_ids = manager.bulk(jobs)

        assert len(job_ids) == 5
        conn = manager.connection("sync")
        assert conn.size("default") == 5

    def test_set_job_resolver(self, manager):
        """Test setting job resolver."""
        def resolver(name: str) -> Job:
            class DynamicJob(Job):
                def handle(self):
                    return f"handled {name}"
            return DynamicJob(payload={})

        manager.set_job_resolver(resolver)

        job_id = manager.push("MyJob")
        assert job_id is not None

        conn = manager.connection("sync")
        assert conn.size("default") == 1

    def test_push_chain(self, manager):
        """Test pushing job chain."""
        job1 = Job(payload={"step": 1}, queue="default")
        job2 = Job(payload={"step": 2}, queue="default")
        job3 = Job(payload={"step": 3}, queue="default")

        job1.chain(job2, job3)

        job_id = manager.push(job1)

        assert job_id == job1.id
        conn = manager.connection("sync")
        # All 3 jobs should be in queue
        assert conn.size("default") == 3

    def test_worker_creation(self, manager):
        """Test creating a worker."""
        worker = manager.worker(connection="sync", queue="default")

        assert isinstance(worker, Worker)
        assert worker._queue == "default"

    def test_worker_with_options(self, manager):
        """Test creating worker with options."""
        options = WorkerOptions(sleep=5, max_jobs=10, timeout=120)
        worker = manager.worker(connection="sync", queue="default", options=options)

        assert worker._options.sleep == 5
        assert worker._options.max_jobs == 10
        assert worker._options.timeout == 120

    def test_fail_job(self, manager):
        """Test handling failed job."""
        job = Job(payload={"data": "test"})
        exception = ValueError("Test error")

        manager.fail(job, exception)

        assert job.is_failed()
        assert job.exception == "Test error"

    def test_retry_job(self, manager):
        """Test retrying a failed job."""
        job = Job(payload={"data": "test"}, id="job-123")
        job.attempts = 3
        job.status = JobStatus.FAILED
        job.exception = "Error"

        # Push job to queue first
        conn = manager.connection("sync")
        conn.push(job, job.to_dict())

        # Retry
        result = manager.retry("job-123")

        assert result is True
        retrieved = conn.get_job("job-123")
        assert retrieved is not None
        assert retrieved.attempts == 0
        assert retrieved.status == JobStatus.PENDING
        assert retrieved.exception is None

    def test_retry_nonexistent_job(self, manager):
        """Test retrying nonexistent job."""
        result = manager.retry("nonexistent")
        assert result is False

    def test_set_default_connection(self, manager):
        """Test setting default connection."""
        manager.set_default_connection("redis")
        assert manager.get_default_connection() == "redis"

    def test_global_manager(self):
        """Test global queue manager functions."""
        # Reset global
        set_queue_manager(None)

        m1 = get_queue_manager()
        m2 = get_queue_manager()

        assert m1 is m2

        # Set custom
        custom = QueueManager()
        set_queue_manager(custom)

        assert get_queue_manager() is custom


class TestQueueManagerWithFailedJobs:
    """Test QueueManager with failed job provider."""

    @pytest.fixture
    def manager(self):
        manager = QueueManager()
        config = {
            "default": "sync",
            "connections": {"sync": {"driver": "sync"}},
            "failed_job_provider": "database",
        }
        manager.set_config(config)
        yield manager

    def test_failed_job_provider_created(self, manager):
        """Test failed job provider is created."""
        assert manager._failed_job_provider is not None
        assert isinstance(manager._failed_job_provider, FailedJobProvider)

    def test_failed_job_logging(self, manager):
        """Test failed job is logged."""
        job = Job(payload={"data": "test"})
        exception = ValueError("Test error")

        manager.fail(job, exception)

        failed_jobs = manager.get_failed_jobs()
        assert len(failed_jobs) == 1
        assert failed_jobs[0].exception == "Test error"

    def test_forget_failed_job(self, manager):
        """Test forgetting a failed job."""
        job = Job(payload={"data": "test"}, id="job-123")
        exception = ValueError("Test error")

        manager.fail(job, exception)
        assert len(manager.get_failed_jobs()) == 1

        result = manager.forget_failed_job("job-123")
        assert result is True
        assert len(manager.get_failed_jobs()) == 0

    def test_flush_failed_jobs(self, manager):
        """Test flushing all failed jobs."""
        job1 = Job(payload={"data": "test1"}, id="job-1")
        job2 = Job(payload={"data": "test2"}, id="job-2")

        manager.fail(job1, ValueError("Error 1"))
        manager.fail(job2, ValueError("Error 2"))

        assert len(manager.get_failed_jobs()) == 2

        result = manager.flush_failed_jobs()
        assert result is True
        assert len(manager.get_failed_jobs()) == 0


class TestJobDispatch:
    """Test job dispatch functionality."""

    def test_should_queue_job_dispatch(self):
        """Test ShouldQueue job can be dispatched."""

        class MyJob(ShouldQueue, Job):
            def handle(self):
                return "handled"

        job = MyJob(payload={"data": "test"})

        # Create manager and push
        manager = QueueManager()
        job_id = manager.push(job)

        assert job_id == job.id
        conn = manager.connection("sync")
        assert conn.size("default") == 1

    def test_dispatchable_job(self):
        """Test Dispatchable job has dispatch methods."""

        class MyJob(Dispatchable, Job):
            def handle(self):
                return "dispatched"

        job = MyJob(payload={})

        # These methods should exist
        assert hasattr(job, "dispatch")
        assert hasattr(job, "dispatch_sync")
        assert hasattr(job, "dispatch_after")