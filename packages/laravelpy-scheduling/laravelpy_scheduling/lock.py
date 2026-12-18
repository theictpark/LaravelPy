"""Lock implementations for scheduling."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import threading
import time
import logging

try:
    import redis
except ImportError:
    redis = None

logger = logging.getLogger(__name__)


class Lock(ABC):
    """Abstract base class for scheduling locks."""

    @abstractmethod
    def acquire(self, name: str, owner: str, ttl: int) -> bool:
        """Try to acquire a lock."""
        pass

    @abstractmethod
    def release(self, name: str, owner: str) -> bool:
        """Release a lock."""
        pass

    @abstractmethod
    def is_locked(self, name: str) -> bool:
        """Check if a lock is held."""
        pass


class InMemoryLock(Lock):
    """In-memory lock implementation for single-server scheduling."""

    def __init__(self):
        self._locks: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()

    def acquire(self, name: str, owner: str, ttl: int) -> bool:
        with self._lock:
            now = time.time()
            if name in self._locks:
                existing_owner, expiry = self._locks[name]
                if expiry > now and existing_owner != owner:
                    return False
            self._locks[name] = (owner, now + ttl)
            return True

    def release(self, name: str, owner: str) -> bool:
        with self._lock:
            if name in self._locks:
                existing_owner, _ = self._locks[name]
                if existing_owner == owner:
                    del self._locks[name]
                    return True
            return False

    def is_locked(self, name: str) -> bool:
        with self._lock:
            now = time.time()
            if name in self._locks:
                _, expiry = self._locks[name]
                return expiry > now
            return False


class RedisLock(Lock):
    """Redis-based distributed lock for multi-server scheduling."""

    def __init__(
        self,
        client: "redis.Redis" | None = None,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: str | None = None,
    ):
        if redis is None:
            raise RuntimeError("redis package required for RedisLock. Install with: pip install redis")
        self._client = client or redis.Redis(
            host=host, port=port, db=db, password=password, decode_responses=True
        )

    def acquire(self, name: str, owner: str, ttl: int) -> bool:
        lock_name = f"laravelpy:schedule:{name}"
        return bool(self._client.set(lock_name, owner, nx=True, ex=ttl))

    def release(self, name: str, owner: str) -> bool:
        lock_name = f"laravelpy:schedule:{name}"
        script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        return self._client.eval(script, 1, lock_name, owner) == 1

    def is_locked(self, name: str) -> bool:
        lock_name = f"laravelpy:schedule:{name}"
        return self._client.exists(lock_name) > 0


class NullLock(Lock):
    """Null lock that always allows acquisition (for testing)."""

    def acquire(self, name: str, owner: str, ttl: int) -> bool:
        return True

    def release(self, name: str, owner: str) -> bool:
        return True

    def is_locked(self, name: str) -> bool:
        return False


__all__ = ["Lock", "InMemoryLock", "RedisLock", "NullLock"]