"""Queue connection interfaces and implementations."""

import abc
import json
import time
import uuid
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass
from threading import Lock as ThreadLock

from laravelpy_queue.job import Job, JobStatus


class ConnectionInterface(abc.ABC):
    """Interface for queue connections."""

    @abc.abstractmethod
    def push(self, job: Job, payload: Dict[str, Any]) -> str:
        """Push a job onto the queue."""
        ...

    @abc.abstractmethod
    def push_raw(self, payload: str, queue: Optional[str] = None) -> str:
        """Push a raw payload onto the queue."""
        ...

    @abc.abstractmethod
    def pop(self, queue: Optional[str] = None) -> Optional[Job]:
        """Pop the next job off the queue."""
        ...

    @abc.abstractmethod
    def size(self, queue: Optional[str] = None) -> int:
        """Get the size of the queue."""
        ...

    @abc.abstractmethod
    def is_empty(self, queue: Optional[str] = None) -> bool:
        """Check if the queue is empty."""
        ...

    @abc.abstractmethod
    def delete(self, job: Job) -> bool:
        """Delete a job from the queue."""
        ...

    @abc.abstractmethod
    def release(self, job: Job, delay: int = 0) -> bool:
        """Release a job back to the queue."""
        ...

    @abc.abstractmethod
    def get_job(self, job_id: str) -> Optional[Job]:
        """Get a job by ID."""
        ...


class SyncConnection(ConnectionInterface):
    """Synchronous queue connection for testing and development."""

    def __init__(self):
        self._queues: Dict[str, List[Job]] = {}
        self._jobs: Dict[str, Job] = {}
        self._lock = ThreadLock()

    def _get_queue(self, queue: Optional[str]) -> str:
        return queue or "default"

    def push(self, job: Job, payload: Dict[str, Any]) -> str:
        with self._lock:
            queue = self._get_queue(job.queue)
            if queue not in self._queues:
                self._queues[queue] = []

            # Apply delay if needed
            if job.delay > 0:
                job.status = JobStatus.PENDING
                # For sync, we'll just store it and handle delay in pop
                pass

            self._queues[queue].append(job)
            self._jobs[job.id] = job
            return job.id

    def push_raw(self, payload: str, queue: Optional[str] = None) -> str:
        queue = self._get_queue(queue)
        job = Job(payload={"raw": payload}, queue=queue)
        return self.push(job, {"raw": payload})

    def pop(self, queue: Optional[str] = None) -> Optional[Job]:
        with self._lock:
            queue = self._get_queue(queue)
            if queue not in self._queues or not self._queues[queue]:
                return None

            job = self._queues[queue].pop(0)
            job.status = JobStatus.PROCESSING
            job.attempts += 1
            return job

    def size(self, queue: Optional[str] = None) -> int:
        with self._lock:
            queue = self._get_queue(queue)
            return len(self._queues.get(queue, []))

    def is_empty(self, queue: Optional[str] = None) -> bool:
        return self.size(queue) == 0

    def delete(self, job: Job) -> bool:
        with self._lock:
            if job.id in self._jobs:
                del self._jobs[job.id]
            queue = self._get_queue(job.queue)
            if queue in self._queues and job in self._queues[queue]:
                self._queues[queue].remove(job)
                return True
            return False

    def release(self, job: Job, delay: int = 0) -> bool:
        with self._lock:
            job.delay = delay
            job.status = JobStatus.PENDING
            queue = self._get_queue(job.queue)
            if queue not in self._queues:
                self._queues[queue] = []
            self._queues[queue].append(job)
            return True

    def get_job(self, job_id: str) -> Optional[Job]:
        with self._lock:
            return self._jobs.get(job_id)


class DatabaseConnection(ConnectionInterface):
    """Database queue connection using SQLAlchemy."""

    def __init__(self, connection, table: str = "jobs", queue: str = "default"):
        self._connection = connection
        self._table = table
        self._default_queue = queue
        self._lock = ThreadLock()

        # Ensure table exists
        self._create_table()

    def _create_table(self):
        with self._lock:
            query = f"""
                CREATE TABLE IF NOT EXISTS {self._table} (
                    id VARCHAR(255) PRIMARY KEY,
                    queue VARCHAR(255) NOT NULL,
                    payload TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    reserved_at INTEGER,
                    available_at INTEGER NOT NULL,
                    created_at INTEGER NOT NULL
                )
            """
            self._connection.execute(query)
            self._connection.commit()

    def _get_queue(self, queue: Optional[str]) -> str:
        return queue or self._default_queue

    def push(self, job: Job, payload: Dict[str, Any]) -> str:
        with self._lock:
            queue = self._get_queue(job.queue)
            available_at = int(time.time()) + job.delay
            created_at = int(time.time())

            import json
            # Store only the user payload, not the full job dict
            user_payload = payload.get("payload", payload)
            payload_json = json.dumps(user_payload)

            query = f"""
                INSERT INTO {self._table} (id, queue, payload, attempts, available_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            self._connection.execute(query, (job.id, queue, payload_json, job.attempts, available_at, created_at))
            self._connection.commit()
            return job.id

    def push_raw(self, payload: str, queue: Optional[str] = None) -> str:
        queue = self._get_queue(queue)
        job = Job(payload={"raw": payload}, queue=queue)
        return self.push(job, {"raw": payload})

    def pop(self, queue: Optional[str] = None) -> Optional[Job]:
        with self._lock:
            queue = self._get_queue(queue)
            now = int(time.time())

            query = f"""
                SELECT id, queue, payload, attempts, reserved_at, available_at, created_at
                FROM {self._table}
                WHERE queue = ? AND (reserved_at IS NULL OR reserved_at < ?) AND available_at <= ?
                ORDER BY available_at ASC
                LIMIT 1
            """
            result = self._connection.execute(query, (queue, now, now)).fetchone()

            if result:
                job_id, job_queue, payload_json, attempts, reserved_at, available_at, created_at = result
                import json
                user_payload = json.loads(payload_json)

                # Reserve the job
                reserved_at = now
                update_query = f"""
                    UPDATE {self._table} SET reserved_at = ?, attempts = attempts + 1 WHERE id = ?
                """
                self._connection.execute(update_query, (reserved_at, job_id))
                self._connection.commit()

                job = Job(
                    id=job_id,
                    queue=job_queue,
                    payload=user_payload,
                    attempts=attempts + 1,
                )
                job.status = JobStatus.PROCESSING
                return job

            return None

    def size(self, queue: Optional[str] = None) -> int:
        with self._lock:
            queue = self._get_queue(queue)
            query = f"SELECT COUNT(*) FROM {self._table} WHERE queue = ?"
            result = self._connection.execute(query, (queue,)).fetchone()
            return result[0] if result else 0

    def is_empty(self, queue: Optional[str] = None) -> bool:
        return self.size(queue) == 0

    def delete(self, job: Job) -> bool:
        with self._lock:
            query = f"DELETE FROM {self._table} WHERE id = ?"
            result = self._connection.execute(query, (job.id,))
            self._connection.commit()
            return result.rowcount > 0

    def release(self, job: Job, delay: int = 0) -> bool:
        with self._lock:
            available_at = int(time.time()) + delay
            query = f"""
                UPDATE {self._table} SET reserved_at = NULL, available_at = ? WHERE id = ?
            """
            self._connection.execute(query, (available_at, job.id))
            self._connection.commit()
            return True

    def get_job(self, job_id: str) -> Optional[Job]:
        with self._lock:
            query = f"""
                SELECT id, queue, payload, attempts, reserved_at, available_at, created_at
                FROM {self._table} WHERE id = ?
            """
            result = self._connection.execute(query, (job_id,)).fetchone()

            if result:
                job_id, job_queue, payload_json, attempts, reserved_at, available_at, created_at = result
                import json
                user_payload = json.loads(payload_json)

                job = Job(
                    id=job_id,
                    queue=job_queue,
                    payload=user_payload,
                    attempts=attempts,
                )
                return job

            return None


class RedisConnection(ConnectionInterface):
    """Redis queue connection."""

    def __init__(self, redis_client, queue: str = "default", prefix: str = "queue:"):
        self._redis = redis_client
        self._default_queue = queue
        self._prefix = prefix

    def _queue_key(self, queue: Optional[str]) -> str:
        queue = queue or self._default_queue
        return f"{self._prefix}{queue}"

    def _job_key(self, job_id: str) -> str:
        return f"{self._prefix}job:{job_id}"

    def push(self, job: Job, payload: Dict[str, Any]) -> str:
        queue = self._queue_key(job.queue)
        available_at = time.time() + job.delay
        created_at = time.time()

        import json
        # Store only the user payload
        user_payload = payload.get("payload", payload)
        job_data = {
            "id": job.id,
            "queue": job.queue,
            "payload": user_payload,
            "attempts": job.attempts,
            "max_attempts": job.max_attempts,
            "timeout": job.timeout,
            "delay": job.delay,
            "created_at": created_at,
            "available_at": available_at,
            "status": job.status.value,
        }

        if job.delay > 0:
            # Use a sorted set for delayed jobs
            self._redis.zadd(f"{queue}:delayed", {json.dumps(job_data): available_at})
        else:
            # Push to main queue
            self._redis.lpush(queue, json.dumps(job_data))

        return job.id

    def push_raw(self, payload: str, queue: Optional[str] = None) -> str:
        queue = self._queue_key(queue)
        job = Job(payload={"raw": payload}, queue=queue or self._default_queue)
        return self.push(job, {"raw": payload})

    def pop(self, queue: Optional[str] = None) -> Optional[Job]:
        queue = self._queue_key(queue)

        # Check for delayed jobs that are ready
        self._release_delayed_jobs(queue)

        # Pop from main queue
        import json
        data = self._redis.rpop(queue)
        if data:
            job_data = json.loads(data)
            job = Job(
                id=job_data["id"],
                queue=job_data["queue"],
                payload=job_data["payload"],
                attempts=job_data["attempts"],
                max_attempts=job_data.get("max_attempts", 3),
                timeout=job_data.get("timeout", 60),
                delay=job_data.get("delay", 0),
            )
            job.status = JobStatus.PROCESSING
            job.attempts += 1
            return job

        return None

    def _release_delayed_jobs(self, queue: str):
        """Move ready delayed jobs to the main queue."""
        now = time.time()
        delayed_key = f"{queue}:delayed"

        import json
        ready_jobs = self._redis.zrangebyscore(delayed_key, 0, now)
        for job_data_json in ready_jobs:
            job_data = json.loads(job_data_json)
            self._redis.lpush(queue, json.dumps(job_data))
            self._redis.zrem(delayed_key, job_data_json)

    def size(self, queue: Optional[str] = None) -> int:
        queue = self._queue_key(queue)
        return self._redis.llen(queue)

    def is_empty(self, queue: Optional[str] = None) -> bool:
        return self.size(queue) == 0

    def delete(self, job: Job) -> bool:
        # For Redis, jobs are deleted when popped
        # This would need a job tracking mechanism
        return True

    def release(self, job: Job, delay: int = 0) -> bool:
        job.delay = delay
        return self.push(job, job.payload) is not None

    def get_job(self, job_id: str) -> Optional[Job]:
        # Not implemented for Redis without additional tracking
        return None