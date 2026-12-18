"""Cache store interfaces and implementations."""

import abc
import json
import os
import time
import pickle
from pathlib import Path
from typing import Any, Optional, List, Dict, Union
from threading import RLock as ThreadLock


class StoreInterface(abc.ABC):
    """Interface for cache stores."""

    @abc.abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Retrieve an item from the cache by key."""
        ...

    @abc.abstractmethod
    def put(self, key: str, value: Any, ttl: int) -> bool:
        """Store an item in the cache for a given number of seconds."""
        ...

    @abc.abstractmethod
    def add(self, key: str, value: Any, ttl: int) -> bool:
        """Store an item in the cache if the key doesn't exist."""
        ...

    @abc.abstractmethod
    def increment(self, key: str, value: int = 1) -> int:
        """Increment the value of an item in the cache."""
        ...

    @abc.abstractmethod
    def decrement(self, key: str, value: int = 1) -> int:
        """Decrement the value of an item in the cache."""
        ...

    @abc.abstractmethod
    def forget(self, key: str) -> bool:
        """Remove an item from the cache."""
        ...

    @abc.abstractmethod
    def flush(self) -> bool:
        """Remove all items from the cache."""
        ...

    @abc.abstractmethod
    def get_prefix(self) -> str:
        """Get the cache key prefix."""
        ...

    @abc.abstractmethod
    def has(self, key: str) -> bool:
        """Determine if an item exists in the cache."""
        ...


class ArrayStore(StoreInterface):
    """In-memory array store for testing and temporary caching."""

    def __init__(self, prefix: str = ""):
        self._data: Dict[str, Dict[str, Any]] = {}
        self._prefix = prefix
        self._lock = ThreadLock()

    def _prefixed_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            key = self._prefixed_key(key)
            if key not in self._data:
                return None
            item = self._data[key]
            if item["expires_at"] is not None and time.time() > item["expires_at"]:
                del self._data[key]
                return None
            return item["value"]

    def put(self, key: str, value: Any, ttl: int) -> bool:
        with self._lock:
            key = self._prefixed_key(key)
            expires_at = time.time() + ttl if ttl > 0 else None
            self._data[key] = {"value": value, "expires_at": expires_at}
            return True

    def add(self, key: str, value: Any, ttl: int) -> bool:
        with self._lock:
            key = self._prefixed_key(key)
            if self.has(key):
                return False
            return self.put(key, value, ttl)

    def increment(self, key: str, value: int = 1) -> int:
        with self._lock:
            key = self._prefixed_key(key)
            current = self.get(key)
            if current is None:
                current = 0
            new_value = int(current) + value
            self.put(key, new_value, 0)
            return new_value

    def decrement(self, key: str, value: int = 1) -> int:
        return self.increment(key, -value)

    def forget(self, key: str) -> bool:
        with self._lock:
            key = self._prefixed_key(key)
            if key in self._data:
                del self._data[key]
                return True
            return False

    def flush(self) -> bool:
        with self._lock:
            self._data.clear()
            return True

    def get_prefix(self) -> str:
        return self._prefix

    def has(self, key: str) -> bool:
        with self._lock:
            key = self._prefixed_key(key)
            if key not in self._data:
                return False
            item = self._data[key]
            if item["expires_at"] is not None and time.time() > item["expires_at"]:
                del self._data[key]
                return False
            return True


class InMemoryStore(ArrayStore):
    """Alias for ArrayStore for Laravel compatibility."""

    pass


class FileStore(StoreInterface):
    """File-based cache store."""

    def __init__(self, directory: str, prefix: str = ""):
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._prefix = prefix
        self._lock = ThreadLock()

    def _file_path(self, key: str) -> Path:
        key = self._prefixed_key(key)
        # Use subdirectories to avoid too many files in one directory
        hash_prefix = key[:2]
        return self._directory / hash_prefix / f"{key}.cache"

    def _prefixed_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            path = self._file_path(key)
            if not path.exists():
                return None

            try:
                with open(path, "rb") as f:
                    data = pickle.load(f)

                if data["expires_at"] is not None and time.time() > data["expires_at"]:
                    path.unlink(missing_ok=True)
                    return None

                return data["value"]
            except Exception:
                path.unlink(missing_ok=True)
                return None

    def put(self, key: str, value: Any, ttl: int) -> bool:
        with self._lock:
            path = self._file_path(key)
            path.parent.mkdir(parents=True, exist_ok=True)

            expires_at = time.time() + ttl if ttl > 0 else None
            data = {"value": value, "expires_at": expires_at}

            try:
                with open(path, "wb") as f:
                    pickle.dump(data, f)
                return True
            except Exception:
                return False

    def add(self, key: str, value: Any, ttl: int) -> bool:
        with self._lock:
            if self.has(key):
                return False
            return self.put(key, value, ttl)

    def increment(self, key: str, value: int = 1) -> int:
        with self._lock:
            current = self.get(key)
            if current is None:
                current = 0
            new_value = int(current) + value
            self.put(key, new_value, 0)
            return new_value

    def decrement(self, key: str, value: int = 1) -> int:
        return self.increment(key, -value)

    def forget(self, key: str) -> bool:
        with self._lock:
            path = self._file_path(key)
            if path.exists():
                path.unlink()
                return True
            return False

    def flush(self) -> bool:
        with self._lock:
            try:
                for path in self._directory.rglob("*.cache"):
                    path.unlink()
                # Remove empty subdirectories
                for subdir in self._directory.iterdir():
                    if subdir.is_dir() and not any(subdir.iterdir()):
                        subdir.rmdir()
                return True
            except Exception:
                return False

    def get_prefix(self) -> str:
        return self._prefix

    def has(self, key: str) -> bool:
        with self._lock:
            path = self._file_path(key)
            if not path.exists():
                return False

            try:
                with open(path, "rb") as f:
                    data = pickle.load(f)

                if data["expires_at"] is not None and time.time() > data["expires_at"]:
                    path.unlink(missing_ok=True)
                    return False

                return True
            except Exception:
                path.unlink(missing_ok=True)
                return False


class DatabaseStore(StoreInterface):
    """Database-based cache store using SQLAlchemy."""

    def __init__(
        self,
        connection,
        table: str = "cache",
        prefix: str = "",
        lock_connection=None,
    ):
        self._connection = connection
        self._table = table
        self._prefix = prefix
        self._lock_connection = lock_connection or connection

    def _prefixed_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def get(self, key: str) -> Optional[Any]:
        key = self._prefixed_key(key)
        query = (
            f"SELECT value FROM {self._table} "
            f"WHERE `key` = ? AND (expires_at IS NULL OR expires_at > ?)"
        )
        result = self._connection.execute(query, (key, time.time())).fetchone()
        if result:
            return pickle.loads(result[0])
        return None

    def put(self, key: str, value: Any, ttl: int) -> bool:
        key = self._prefixed_key(key)
        expires_at = int(time.time() + ttl) if ttl > 0 else None
        value_bytes = pickle.dumps(value)

        query = (
            f"INSERT OR REPLACE INTO {self._table} (`key`, value, expires_at) "
            f"VALUES (?, ?, ?)"
        )
        self._connection.execute(query, (key, value_bytes, expires_at))
        self._connection.commit()
        return True

    def add(self, key: str, value: Any, ttl: int) -> bool:
        key = self._prefixed_key(key)
        if self.has(key):
            return False
        return self.put(key, value, ttl)

    def increment(self, key: str, value: int = 1) -> int:
        current = self.get(key)
        if current is None:
            current = 0
        new_value = int(current) + value
        self.put(key, new_value, 0)
        return new_value

    def decrement(self, key: str, value: int = 1) -> int:
        return self.increment(key, -value)

    def forget(self, key: str) -> bool:
        key = self._prefixed_key(key)
        query = f"DELETE FROM {self._table} WHERE `key` = ?"
        result = self._connection.execute(query, (key,))
        self._connection.commit()
        return result.rowcount > 0

    def flush(self) -> bool:
        query = f"DELETE FROM {self._table}"
        self._connection.execute(query)
        self._connection.commit()
        return True

    def get_prefix(self) -> str:
        return self._prefix

    def has(self, key: str) -> bool:
        key = self._prefixed_key(key)
        query = (
            f"SELECT 1 FROM {self._table} "
            f"WHERE `key` = ? AND (expires_at IS NULL OR expires_at > ?)"
        )
        result = self._connection.execute(query, (key, time.time())).fetchone()
        return result is not None


class RedisStore(StoreInterface):
    """Redis-based cache store."""

    def __init__(
        self,
        redis_client,
        prefix: str = "",
        connection=None,
    ):
        self._redis = redis_client
        self._prefix = prefix
        self._connection = connection

    def _prefixed_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def get(self, key: str) -> Optional[Any]:
        key = self._prefixed_key(key)
        data = self._redis.get(key)
        if data is not None:
            return pickle.loads(data)
        return None

    def put(self, key: str, value: Any, ttl: int) -> bool:
        key = self._prefixed_key(key)
        data = pickle.dumps(value)
        if ttl > 0:
            return self._redis.setex(key, ttl, data)
        return self._redis.set(key, data)

    def add(self, key: str, value: Any, ttl: int) -> bool:
        key = self._prefixed_key(key)
        data = pickle.dumps(value)
        if ttl > 0:
            return self._redis.set(key, data, ex=ttl, nx=True)
        return self._redis.set(key, data, nx=True)

    def increment(self, key: str, value: int = 1) -> int:
        key = self._prefixed_key(key)
        return self._redis.incrby(key, value)

    def decrement(self, key: str, value: int = 1) -> int:
        key = self._prefixed_key(key)
        return self._redis.decrby(key, value)

    def forget(self, key: str) -> bool:
        key = self._prefixed_key(key)
        return self._redis.delete(key) > 0

    def flush(self) -> bool:
        # Flush only keys with our prefix
        pattern = f"{self._prefix}*"
        keys = self._redis.keys(pattern)
        if keys:
            self._redis.delete(*keys)
        return True

    def get_prefix(self) -> str:
        return self._prefix

    def has(self, key: str) -> bool:
        key = self._prefixed_key(key)
        return self._redis.exists(key) > 0