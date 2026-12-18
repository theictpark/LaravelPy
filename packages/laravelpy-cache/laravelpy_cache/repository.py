"""Cache repository providing a unified API for cache operations."""

import time
from typing import Any, Callable, Optional, List, Dict, Union
from functools import wraps

from laravelpy_cache.stores import StoreInterface
from laravelpy_cache.lock import Lock, LockProvider


class CacheRepository:
    """Cache repository providing a fluent API for cache operations."""

    def __init__(self, store: StoreInterface, prefix: str = ""):
        self._store = store
        self._prefix = prefix

    def _prefix_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve an item from the cache."""
        value = self._store.get(self._prefix_key(key))
        return value if value is not None else default

    def has(self, key: str) -> bool:
        """Determine if an item exists in the cache."""
        return self._store.has(self._prefix_key(key))

    def put(self, key: str, value: Any, ttl: int = 0) -> bool:
        """Store an item in the cache for a given number of seconds."""
        return self._store.put(self._prefix_key(key), value, ttl)

    def add(self, key: str, value: Any, ttl: int = 0) -> bool:
        """Store an item in the cache if the key doesn't exist."""
        return self._store.add(self._prefix_key(key), value, ttl)

    def remember(self, key: str, ttl: int, callback: Callable[[], Any]) -> Any:
        """Get an item from the cache, or execute the callback and store the result."""
        if self.has(key):
            return self.get(key)

        value = callback()
        self.put(key, value, ttl)
        return value

    def remember_forever(self, key: str, callback: Callable[[], Any]) -> Any:
        """Get an item from the cache, or execute the callback and store the result forever."""
        return self.remember(key, 0, callback)

    def pull(self, key: str, default: Any = None) -> Any:
        """Get an item from the cache and delete it."""
        value = self.get(key, default)
        self.forget(key)
        return value

    def forget(self, key: str) -> bool:
        """Remove an item from the cache."""
        return self._store.forget(self._prefix_key(key))

    def flush(self) -> bool:
        """Remove all items from the cache."""
        return self._store.flush()

    def increment(self, key: str, value: int = 1) -> int:
        """Increment the value of an item in the cache."""
        return self._store.increment(self._prefix_key(key), value)

    def decrement(self, key: str, value: int = 1) -> int:
        """Decrement the value of an item in the cache."""
        return self._store.decrement(self._prefix_key(key), value)

    def touch(self, key: str, ttl: int) -> bool:
        """Update the TTL of an item in the cache."""
        value = self.get(key)
        if value is None:
            return False
        return self.put(key, value, ttl)

    def get_store(self) -> StoreInterface:
        """Get the underlying store instance."""
        return self._store

    def set_store(self, store: StoreInterface) -> None:
        """Set the underlying store instance."""
        self._store = store

    def prefix(self, prefix: str) -> "CacheRepository":
        """Create a new repository with an additional prefix."""
        return CacheRepository(self._store, f"{self._prefix}{prefix}")

    def tags(self, *tags: str) -> "TaggedCache":
        """Create a tagged cache instance."""
        return TaggedCache(self, list(tags))


class TaggedCache:
    """Cache repository with tag support."""

    def __init__(self, repository: CacheRepository, tags: List[str]):
        self._repository = repository
        self._tags = tags
        self._tag_prefix = f"tag:{':'.join(sorted(tags))}:"

    def _tagged_key(self, key: str) -> str:
        return f"{self._tag_prefix}{key}"

    def get(self, key: str, default: Any = None) -> Any:
        return self._repository.get(self._tagged_key(key), default)

    def has(self, key: str) -> bool:
        return self._repository.has(self._tagged_key(key))

    def put(self, key: str, value: Any, ttl: int = 0) -> bool:
        return self._repository.put(self._tagged_key(key), value, ttl)

    def add(self, key: str, value: Any, ttl: int = 0) -> bool:
        return self._repository.add(self._tagged_key(key), value, ttl)

    def remember(self, key: str, ttl: int, callback: Callable[[], Any]) -> Any:
        return self._repository.remember(self._tagged_key(key), ttl, callback)

    def remember_forever(self, key: str, callback: Callable[[], Any]) -> Any:
        return self._repository.remember_forever(self._tagged_key(key), callback)

    def pull(self, key: str, default: Any = None) -> Any:
        return self._repository.pull(self._tagged_key(key), default)

    def forget(self, key: str) -> bool:
        return self._repository.forget(self._tagged_key(key))

    def flush(self) -> bool:
        """Flush all items for these tags."""
        # This is a simplified implementation - in a real scenario,
        # you'd want to track tagged keys for efficient flushing
        return self._repository.flush()

    def increment(self, key: str, value: int = 1) -> int:
        return self._repository.increment(self._tagged_key(key), value)

    def decrement(self, key: str, value: int = 1) -> int:
        return self._repository.decrement(self._tagged_key(key), value)

    def tags(self, *tags: str) -> "TaggedCache":
        """Add more tags to the cache."""
        combined_tags = self._tags + list(tags)
        return TaggedCache(self._repository, combined_tags)


class CacheManager:
    """Cache manager for managing multiple cache stores."""

    def __init__(self, app=None):
        self._app = app
        self._stores: Dict[str, CacheRepository] = {}
        self._config: Dict[str, Dict[str, Any]] = {}
        self._default_driver: Optional[str] = None

    def set_config(self, config: Dict[str, Any]) -> None:
        """Set the cache configuration."""
        self._config = config.get("stores", {})
        self._default_driver = config.get("default", "file")

    def get_config(self) -> Dict[str, Any]:
        """Get the cache configuration."""
        return {"default": self._default_driver, "stores": self._config}

    def store(self, name: Optional[str] = None) -> CacheRepository:
        """Get a cache store instance by name."""
        name = name or self._default_driver or "file"

        if name in self._stores:
            return self._stores[name]

        if name not in self._config:
            raise ValueError(f"Cache store '{name}' not configured")

        store_config = self._config[name]
        driver = store_config.get("driver", "file")

        store = self._create_store(driver, store_config)
        repository = CacheRepository(store, store_config.get("prefix", ""))

        self._stores[name] = repository
        return repository

    def _create_store(self, driver: str, config: Dict[str, Any]) -> StoreInterface:
        """Create a store instance based on driver."""
        from laravelpy_cache.stores import (
            FileStore,
            DatabaseStore,
            RedisStore,
            ArrayStore,
            InMemoryStore,
        )

        if driver == "file":
            return FileStore(
                config.get("path", "storage/cache"),
                config.get("prefix", ""),
            )
        elif driver == "database":
            # Connection would be injected from the app
            connection = config.get("connection")
            if connection is None and self._app:
                connection = self._app.make("db")
            return DatabaseStore(
                connection,
                config.get("table", "cache"),
                config.get("prefix", ""),
            )
        elif driver == "redis":
            redis_client = config.get("client")
            if redis_client is None and self._app:
                redis_client = self._app.make("redis")
            return RedisStore(
                redis_client,
                config.get("prefix", ""),
            )
        elif driver == "array":
            return ArrayStore(config.get("prefix", ""))
        elif driver == "memory":
            return InMemoryStore(config.get("prefix", ""))
        else:
            raise ValueError(f"Unsupported cache driver: {driver}")

    def driver(self, name: Optional[str] = None) -> CacheRepository:
        """Alias for store()."""
        return self.store(name)

    def extend(self, driver: str, callback: Callable[..., StoreInterface]) -> None:
        """Register a custom driver creator."""
        # Store the callback for later use
        if not hasattr(self, "_custom_drivers"):
            self._custom_drivers = {}
        self._custom_drivers[driver] = callback

    def get_default_driver(self) -> str:
        """Get the default cache driver."""
        return self._default_driver or "file"

    def set_default_driver(self, name: str) -> None:
        """Set the default cache driver."""
        self._default_driver = name

    def __getattr__(self, name: str) -> Any:
        """Proxy unknown methods to the default store."""
        return getattr(self.store(), name)