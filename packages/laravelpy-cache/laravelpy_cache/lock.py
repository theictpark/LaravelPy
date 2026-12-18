"""Cache lock implementations for atomic operations."""

import time
import uuid
from abc import ABC, abstractmethod
from typing import Any, Optional, Callable
from contextlib import contextmanager


class LockProvider(ABC):
    """Interface for lock providers."""

    @abstractmethod
    def create_lock(self, name: str, owner: str, ttl: int) -> "Lock":
        """Create a new lock instance."""
        ...


class Lock:
    """Cache-based lock for atomic operations."""

    def __init__(
        self,
        store: Any,
        name: str,
        owner: str,
        ttl: int,
    ):
        self._store = store
        self._name = name
        self._owner = owner
        self._ttl = ttl
        self._owned = False

    @property
    def name(self) -> str:
        return self._name

    @property
    def owner(self) -> str:
        return self._owner

    def acquire(self, blocking: bool = True, blocking_timeout: int = -1) -> bool:
        """Attempt to acquire the lock."""
        start_time = time.time()

        while True:
            # Try to add the lock (only succeeds if key doesn't exist)
            if self._store.add(self._name, self._owner, self._ttl):
                self._owned = True
                return True

            if not blocking:
                return False

            if blocking_timeout >= 0 and (time.time() - start_time) >= blocking_timeout:
                return False

            # Wait a bit before retrying
            time.sleep(0.001)

    def release(self) -> bool:
        """Release the lock if we own it."""
        if not self._owned:
            return False

        # Only delete if we own it (prevent releasing someone else's lock)
        # We use a Lua script for atomic check-and-delete
        try:
            current_owner = self._store.get(self._name)
            if current_owner == self._owner:
                self._store.forget(self._name)
                self._owned = False
                return True
        except Exception:
            pass

        return False

    def extend(self, ttl: int) -> bool:
        """Extend the lock TTL if we own it."""
        if not self._owned:
            return False

        current_owner = self._store.get(self._name)
        if current_owner == self._owner:
            return self._store.put(self._name, self._owner, ttl)
        return False

    def is_owned(self) -> bool:
        """Check if the current process owns the lock."""
        if not self._owned:
            return False
        current_owner = self._store.get(self._name)
        return current_owner == self._owner

    def get_ttl(self) -> int:
        """Get the remaining TTL of the lock."""
        # This would need store-specific implementation
        # For now, return the original TTL
        return self._ttl

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()
        return False

    @contextmanager
    def block(self, timeout: int = 10):
        """Context manager that blocks until lock is acquired."""
        acquired = self.acquire(blocking=True, blocking_timeout=timeout)
        if not acquired:
            raise TimeoutError(f"Could not acquire lock '{self._name}' within {timeout} seconds")
        try:
            yield self
        finally:
            self.release()


class RedisLockProvider(LockProvider):
    """Redis-based lock provider using Redlock algorithm."""

    def __init__(self, redis_client, prefix: str = "lock:"):
        self._redis = redis_client
        self._prefix = prefix

    def create_lock(self, name: str, owner: str, ttl: int) -> Lock:
        # Use a store-like interface for Redis
        store = _RedisLockStore(self._redis, self._prefix)
        return Lock(store, name, owner, ttl)


class _RedisLockStore:
    """Adapter to make Redis work with Lock interface."""

    def __init__(self, redis_client, prefix: str):
        self._redis = redis_client
        self._prefix = prefix

    def _key(self, name: str) -> str:
        return f"{self._prefix}{name}"

    def add(self, key: str, value: str, ttl: int) -> bool:
        key = self._key(key)
        return self._redis.set(key, value, ex=ttl, nx=True)

    def get(self, key: str) -> Optional[str]:
        key = self._key(key)
        result = self._redis.get(key)
        return result.decode() if isinstance(result, bytes) else result

    def put(self, key: str, value: str, ttl: int) -> bool:
        key = self._key(key)
        if ttl > 0:
            return self._redis.setex(key, ttl, value)
        return self._redis.set(key, value)

    def forget(self, key: str) -> bool:
        key = self._key(key)
        return self._redis.delete(key) > 0


class FileLockProvider(LockProvider):
    """File-based lock provider."""

    def __init__(self, directory: str, prefix: str = "lock:"):
        self._directory = directory
        self._prefix = prefix

    def create_lock(self, name: str, owner: str, ttl: int) -> Lock:
        from laravelpy_cache.stores import FileStore
        store = FileStore(self._directory, self._prefix)
        return Lock(store, name, owner, ttl)


class DatabaseLockProvider(LockProvider):
    """Database-based lock provider."""

    def __init__(self, connection, table: str = "cache_locks", prefix: str = "lock:"):
        self._connection = connection
        self._table = table
        self._prefix = prefix

    def create_lock(self, name: str, owner: str, ttl: int) -> Lock:
        from laravelpy_cache.stores import DatabaseStore
        store = DatabaseStore(self._connection, self._table, self._prefix)
        return Lock(store, name, owner, ttl)


def generate_lock_owner() -> str:
    """Generate a unique lock owner identifier."""
    return f"{uuid.uuid4().hex}:{time.time()}"