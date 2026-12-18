"""Tests for the Job class."""

import pytest
from datetime import datetime
from laravelpy_queue.job import Job, JobStatus, ShouldQueue, Dispatchable


class TestJob:
    """Test Job base class."""

    def test_job_creation(self):
        """Test basic job creation."""
        job = Job(payload={"data": "test"})
        assert job.id is not None
        assert job.payload == {"data": "test"}
        assert job.status == JobStatus.PENDING
        assert job.attempts == 0
        assert job.max_attempts == 3
        assert job.timeout == 60

    def test_job_with_custom_values(self):
        """Test job creation with custom values."""
        job = Job(
            payload={"key": "value"},
            connection="redis",
            queue="emails",
            delay=10,
            max_attempts=5,
            timeout=120,
        )
        assert job.connection == "redis"
        assert job.queue == "emails"
        assert job.delay == 10
        assert job.max_attempts == 5
        assert job.timeout == 120

    def test_job_to_dict(self):
        """Test job serialization to dict."""
        job = Job(payload={"test": "data"}, queue="default")
        data = job.to_dict()

        assert data["job_class"] == "Job"
        assert data["payload"] == {"test": "data"}
        assert data["queue"] == "default"
        assert data["delay"] == 0
        assert data["attempts"] == 0
        assert data["max_attempts"] == 3
        assert data["timeout"] == 60
        assert "id" in data
        assert "created_at" in data
        assert data["status"] == "pending"
        assert data["middleware"] == []
        assert data["chain"] == []
        assert data["batch_id"] is None

    def test_job_from_dict(self):
        """Test job deserialization from dict."""
        original = Job(payload={"key": "value"}, queue="test")
        data = original.to_dict()

        restored = Job.from_dict(data)

        assert restored.id == original.id
        assert restored.payload == original.payload
        assert restored.queue == original.queue
        assert restored.status == original.status
        assert restored.attempts == original.attempts

    def test_job_chain(self):
        """Test job chaining."""
        job1 = Job(payload={"step": 1})
        job2 = Job(payload={"step": 2})
        job3 = Job(payload={"step": 3})

        job1.chain(job2, job3)

        assert len(job1.chained_jobs) == 2
        assert job1.chained_jobs[0].payload == {"step": 2}
        assert job1.chained_jobs[1].payload == {"step": 3}

    def test_job_methods(self):
        """Test job fluent methods."""
        job = Job(payload={})

        # Test on_connection
        assert job.on_connection("redis").connection == "redis"

        # Test on_queue
        assert job.on_queue("emails").queue == "emails"

        # Test with_delay
        assert job.with_delay(30).delay == 30

        # Test tries
        assert job.tries(10).max_attempts == 10

        # Test timeout_after
        assert job.timeout_after(300).timeout == 300

        # Test with_batch
        assert job.with_batch("batch-123").batch_id == "batch-123"

    def test_job_failed_handling(self):
        """Test job failure handling."""
        job = Job(payload={})

        try:
            raise ValueError("Test error")
        except ValueError as e:
            job.fail(e)

        assert job.status == JobStatus.FAILED
        assert job.exception == "Test error"
        assert job.traceback is not None
        assert "ValueError" in job.traceback

    def test_job_retry_after(self):
        """Test job retry_after method."""
        job = Job(payload={})
        job.retry_after(60)

        assert job.delay == 60
        assert job.status == JobStatus.RETRYING

    def test_job_release(self):
        """Test job release method."""
        job = Job(payload={})
        job.release(30)

        assert job.delay == 30
        assert job.status == JobStatus.PENDING

    def test_job_delete(self):
        """Test job delete method."""
        job = Job(payload={})
        job.delete()

        assert job.status == JobStatus.COMPLETED

    def test_job_is_failed(self):
        """Test job is_failed method."""
        job = Job(payload={})
        assert not job.is_failed()

        job.status = JobStatus.FAILED
        assert job.is_failed()

    def test_job_has_exceeded_max_attempts(self):
        """Test has_exceeded_max_attempts method."""
        job = Job(payload={}, max_attempts=3)
        assert not job.has_exceeded_max_attempts()

        job.attempts = 3
        assert job.has_exceeded_max_attempts()

        job.attempts = 2
        assert not job.has_exceeded_max_attempts()


class TestShouldQueue:
    """Test ShouldQueue mixin."""

    def test_should_queue_mixin(self):
        """Test ShouldQueue mixin initialization."""

        class MyJob(ShouldQueue, Job):
            pass

        job = MyJob(payload={"test": "data"})
        assert job.should_queue is True
        assert job.payload == {"test": "data"}

    def test_should_queue_fluent_methods(self):
        """Test ShouldQueue fluent methods."""

        class MyJob(ShouldQueue, Job):
            pass

        job = MyJob(payload={})

        assert job.on_connection("redis").connection == "redis"
        assert job.on_queue("high").queue == "high"
        assert job.with_delay(10).delay == 10
        assert job.tries(5).max_attempts == 5
        assert job.timeout_after(60).timeout == 60

        job2 = Job(payload={})
        job.chain(job2)
        assert len(job.chained_jobs) == 1


class TestDispatchable:
    """Test Dispatchable mixin."""

    def test_dispatchable_mixin(self):
        """Test Dispatchable mixin provides dispatch methods."""

        class MyJob(Dispatchable, Job):
            def handle(self):
                return "handled"

        job = MyJob(payload={})

        # Check methods exist
        assert hasattr(job, "dispatch")
        assert hasattr(job, "dispatch_sync")
        assert hasattr(job, "dispatch_after")


class TestJobStatus:
    """Test JobStatus enum."""

    def test_job_status_values(self):
        """Test JobStatus enum values."""
        assert JobStatus.PENDING.value == "pending"
        assert JobStatus.PROCESSING.value == "processing"
        assert JobStatus.COMPLETED.value == "completed"
        assert JobStatus.FAILED.value == "failed"
        assert JobStatus.RETRYING.value == "retrying"

    def test_job_status_from_string(self):
        """Test JobStatus from string."""
        assert JobStatus("pending") == JobStatus.PENDING
        assert JobStatus("processing") == JobStatus.PROCESSING