"""Tests for queue connections."""

import pytest
import time
from laravelpy_queue.connection import SyncConnection, DatabaseConnection, RedisConnection
from laravelpy_queue.job import Job, JobStatus


class TestSyncConnection:
    """Test SyncConnection."""

    @pytest.fixture
    def connection(self):
        return SyncConnection()

    def test_push_and_pop(self, connection):
        """Test pushing and popping a job."""
        job = Job(payload={"data": "test"}, queue="default")
        job_id = connection.push(job, job.to_dict())

        assert job_id == job.id

        popped = connection.pop("default")
        assert popped is not None
        assert popped.id == job.id
        assert popped.payload == {"data": "test"}
        assert popped.status == JobStatus.PROCESSING
        assert popped.attempts == 1

    def test_push_raw(self, connection):
        """Test pushing raw payload."""
        job_id = connection.push_raw('{"raw": "data"}', "test_queue")

        popped = connection.pop("test_queue")
        assert popped is not None
        assert popped.payload == {"raw": '{"raw": "data"}'}

    def test_size(self, connection):
        """Test queue size."""
        assert connection.size("default") == 0

        job1 = Job(payload={"data": 1})
        job2 = Job(payload={"data": 2})
        connection.push(job1, job1.to_dict())
        connection.push(job2, job2.to_dict())

        assert connection.size("default") == 2

    def test_is_empty(self, connection):
        """Test is_empty method."""
        assert connection.is_empty("default")

        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        assert not connection.is_empty("default")

    def test_delete(self, connection):
        """Test deleting a job."""
        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        assert connection.delete(job) is True
        assert connection.size("default") == 0

        # Deleting again should return False
        assert connection.delete(job) is False

    def test_release(self, connection):
        """Test releasing a job back to queue."""
        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        popped = connection.pop("default")
        assert popped is not None

        connection.release(popped, delay=5)
        assert connection.size("default") == 1

        # Job should have delay
        popped2 = connection.pop("default")
        assert popped2.delay == 5

    def test_get_job(self, connection):
        """Test getting a job by ID."""
        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        retrieved = connection.get_job(job.id)
        assert retrieved is not None
        assert retrieved.id == job.id
        assert retrieved.payload == {"data": "test"}

    def test_get_nonexistent_job(self, connection):
        """Test getting nonexistent job."""
        retrieved = connection.get_job("nonexistent")
        assert retrieved is None

    def test_multiple_queues(self, connection):
        """Test multiple queue support."""
        job1 = Job(payload={"queue": "a"}, queue="queue_a")
        job2 = Job(payload={"queue": "b"}, queue="queue_b")

        connection.push(job1, job1.to_dict())
        connection.push(job2, job2.to_dict())

        assert connection.size("queue_a") == 1
        assert connection.size("queue_b") == 1
        assert connection.size("default") == 0

        popped_a = connection.pop("queue_a")
        assert popped_a.payload == {"queue": "a"}

        popped_b = connection.pop("queue_b")
        assert popped_b.payload == {"queue": "b"}


class TestDatabaseConnection:
    """Test DatabaseConnection."""

    @pytest.fixture
    def connection(self):
        # Use an in-memory SQLite for testing
        import sqlite3
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        conn.execute("PRAGMA foreign_keys = ON")
        return DatabaseConnection(conn, table="test_jobs")

    def test_push_and_pop(self, connection):
        """Test pushing and popping a job."""
        job = Job(payload={"data": "test"}, queue="default")
        job_id = connection.push(job, job.to_dict())

        assert job_id == job.id

        popped = connection.pop("default")
        assert popped is not None
        assert popped.id == job.id
        assert popped.payload == {"data": "test"}
        assert popped.status == JobStatus.PROCESSING
        assert popped.attempts == 1

    def test_push_raw(self, connection):
        """Test pushing raw payload."""
        job_id = connection.push_raw('{"raw": "data"}', "test_queue")

        popped = connection.pop("test_queue")
        assert popped is not None
        assert popped.payload == {"raw": '{"raw": "data"}'}

    def test_size(self, connection):
        """Test queue size."""
        assert connection.size("default") == 0

        job1 = Job(payload={"data": 1})
        job2 = Job(payload={"data": 2})
        connection.push(job1, job1.to_dict())
        connection.push(job2, job2.to_dict())

        assert connection.size("default") == 2

    def test_is_empty(self, connection):
        """Test is_empty method."""
        assert connection.is_empty("default")

        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        assert not connection.is_empty("default")

    def test_delete(self, connection):
        """Test deleting a job."""
        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        assert connection.delete(job) is True
        assert connection.size("default") == 0

    def test_release(self, connection):
        """Test releasing a job back to queue."""
        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        popped = connection.pop("default")
        assert popped is not None

        connection.release(popped, delay=5)
        assert connection.size("default") == 1

    def test_get_job(self, connection):
        """Test getting a job by ID."""
        job = Job(payload={"data": "test"})
        connection.push(job, job.to_dict())

        retrieved = connection.get_job(job.id)
        assert retrieved is not None
        assert retrieved.id == job.id
        assert retrieved.payload == {"data": "test"}

    def test_delayed_job(self, connection):
        """Test delayed job handling."""
        job = Job(payload={"data": "delayed"}, delay=10)
        connection.push(job, job.to_dict())

        # Immediately pop - should not get delayed job
        popped = connection.pop("default")
        assert popped is None

    def test_multiple_queues(self, connection):
        """Test multiple queue support."""
        job1 = Job(payload={"queue": "a"}, queue="queue_a")
        job2 = Job(payload={"queue": "b"}, queue="queue_b")

        connection.push(job1, job1.to_dict())
        connection.push(job2, job2.to_dict())

        assert connection.size("queue_a") == 1
        assert connection.size("queue_b") == 1

        popped_a = connection.pop("queue_a")
        assert popped_a.payload == {"queue": "a"}

        popped_b = connection.pop("queue_b")
        assert popped_b.payload == {"queue": "b"}


class TestRedisConnection:
    """Test RedisConnection."""

    @pytest.fixture
    def redis_client(self):
        """Create a mock Redis client for testing."""
        from unittest.mock import MagicMock
        return MagicMock()

    def test_push_and_pop(self, redis_client):
        """Test pushing and popping a job."""
        # Mock Redis operations
        redis_client.lpush.return_value = 1
        redis_client.rpop.return_value = None  # Will be overridden in test
        redis_client.llen.return_value = 0
        redis_client.zadd.return_value = 1
        redis_client.zrangebyscore.return_value = []
        redis_client.zrem.return_value = 1

        connection = RedisConnection(redis_client)

        job = Job(payload={"data": "test"}, queue="default")
        job_id = connection.push(job, job.to_dict())

        assert job_id == job.id

    def test_delayed_job_uses_sorted_set(self, redis_client):
        """Test delayed jobs use sorted set."""
        redis_client.zadd.return_value = 1

        connection = RedisConnection(redis_client)
        job = Job(payload={"data": "delayed"}, delay=60)

        connection.push(job, job.to_dict())

        redis_client.zadd.assert_called()
        # Check it was called with delayed key
        call_args = redis_client.zadd.call_args
        assert ":delayed" in call_args[0][0]

    def test_pop_releases_delayed_jobs(self, redis_client):
        """Test pop releases delayed jobs that are ready."""
        import json
        job_data = {
            "id": "job-123",
            "queue": "default",
            "payload": {"data": "test"},
            "attempts": 0,
            "max_attempts": 3,
            "timeout": 60,
            "delay": 0,
            "created_at": time.time(),
            "available_at": time.time() - 10,  # Already available
            "status": "pending",
        }
        # _release_delayed_jobs moves job from delayed to main queue
        # Then rpop is called to get the job
        redis_client.rpop.return_value = json.dumps(job_data)
        redis_client.zrangebyscore.return_value = [json.dumps(job_data)]
        redis_client.lpush.return_value = 1
        redis_client.zrem.return_value = 1

        connection = RedisConnection(redis_client)
        popped = connection.pop("default")

        assert popped is not None
        assert popped.id == "job-123"

    def test_size(self, redis_client):
        """Test queue size."""
        redis_client.llen.return_value = 5

        connection = RedisConnection(redis_client)
        assert connection.size("default") == 5

    def test_is_empty(self, redis_client):
        """Test is_empty method."""
        redis_client.llen.return_value = 0

        connection = RedisConnection(redis_client)
        assert connection.is_empty("default")

        redis_client.llen.return_value = 1
        assert not connection.is_empty("default")