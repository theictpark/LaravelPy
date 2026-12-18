"""Tests for the laravelpy-cache package."""

import pytest
import tempfile
import time
from pathlib import Path

from laravelpy_cache.stores import (
    ArrayStore,
    FileStore,
    InMemoryStore,
)
from laravelpy_cache.repository import CacheRepository, TaggedCache, CacheManager
from laravelpy_cache.lock import Lock, generate_lock_owner


class TestArrayStore:
    """Tests for the ArrayStore."""

    def test_put_and_get(self):
        store = ArrayStore()
        store.put("key1", "value1", 60)
        assert store.get("key1") == "value1"

    def test_get_nonexistent(self):
        store = ArrayStore()
        assert store.get("nonexistent") is None

    def test_has(self):
        store = ArrayStore()
        store.put("key1", "value1", 60)
        assert store.has("key1") is True
        assert store.has("nonexistent") is False

    def test_forget(self):
        store = ArrayStore()
        store.put("key1", "value1", 60)
        assert store.forget("key1") is True
        assert store.has("key1") is False

    def test_flush(self):
        store = ArrayStore()
        store.put("key1", "value1", 60)
        store.put("key2", "value2", 60)
        store.flush()
        assert store.has("key1") is False
        assert store.has("key2") is False

    def test_increment(self):
        store = ArrayStore()
        store.put("counter", 5, 60)
        assert store.increment("counter") == 6
        assert store.increment("counter", 2) == 8

    def test_decrement(self):
        store = ArrayStore()
        store.put("counter", 10, 60)
        assert store.decrement("counter") == 9
        assert store.decrement("counter", 3) == 6

    def test_add_existing(self):
        store = ArrayStore()
        store.put("key1", "value1", 60)
        assert store.add("key1", "value2", 60) is False
        assert store.get("key1") == "value1"

    def test_add_new(self):
        store = ArrayStore()
        assert store.add("key1", "value1", 60) is True
        assert store.get("key1") == "value1"

    def test_expiration(self):
        store = ArrayStore()
        store.put("key1", "value1", 1)  # 1 second TTL
        assert store.has("key1") is True
        time.sleep(1.1)
        assert store.has("key1") is False
        assert store.get("key1") is None

    def test_prefix(self):
        store = ArrayStore(prefix="test:")
        store.put("key1", "value1", 60)
        assert store.has("key1") is True
        assert store.get("key1") == "value1"  # Prefix is applied automatically
        # Check internal storage has the prefix
        assert "test:key1" in store._data

    def test_zero_ttl_means_forever(self):
        store = ArrayStore()
        store.put("key1", "value1", 0)  # TTL 0 = forever
        time.sleep(0.1)
        assert store.has("key1") is True


class TestFileStore:
    """Tests for the FileStore."""

    def test_put_and_get(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = FileStore(tmpdir)
            store.put("key1", "value1", 60)
            assert store.get("key1") == "value1"

    def test_complex_objects(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = FileStore(tmpdir)
            data = {"list": [1, 2, 3], "dict": {"nested": "value"}}
            store.put("key1", data, 60)
            assert store.get("key1") == data

    def test_expiration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = FileStore(tmpdir)
            store.put("key1", "value1", 1)
            assert store.has("key1") is True
            time.sleep(1.1)
            assert store.has("key1") is False

    def test_flush(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = FileStore(tmpdir)
            store.put("key1", "value1", 60)
            store.put("key2", "value2", 60)
            store.flush()
            assert store.has("key1") is False
            assert store.has("key2") is False


class TestInMemoryStore:
    """Tests for the InMemoryStore (alias for ArrayStore)."""

    def test_basic_operations(self):
        store = InMemoryStore()
        store.put("key1", "value1", 60)
        assert store.get("key1") == "value1"
        store.forget("key1")
        assert store.get("key1") is None


class TestCacheRepository:
    """Tests for the CacheRepository."""

    def test_basic_operations(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        repo.put("key1", "value1", 60)
        assert repo.get("key1") == "value1"
        assert repo.has("key1") is True
        repo.forget("key1")
        assert repo.has("key1") is False

    def test_get_with_default(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        assert repo.get("nonexistent", "default") == "default"

    def test_remember(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        call_count = 0

        def callback():
            nonlocal call_count
            call_count += 1
            return "computed"

        assert repo.remember("key1", 60, callback) == "computed"
        assert call_count == 1
        # Second call should use cache
        assert repo.remember("key1", 60, callback) == "computed"
        assert call_count == 1

    def test_remember_forever(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        call_count = 0

        def callback():
            nonlocal call_count
            call_count += 1
            return "forever"

        assert repo.remember_forever("key1", callback) == "forever"
        assert call_count == 1

    def test_pull(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        repo.put("key1", "value1", 60)
        assert repo.pull("key1") == "value1"
        assert repo.has("key1") is False

    def test_pull_nonexistent(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        assert repo.pull("nonexistent", "default") == "default"

    def test_increment_decrement(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        repo.put("counter", 10, 60)
        assert repo.increment("counter") == 11
        assert repo.increment("counter", 5) == 16
        assert repo.decrement("counter") == 15
        assert repo.decrement("counter", 3) == 12

    def test_touch(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        repo.put("key1", "value1", 1)
        time.sleep(1.1)
        assert repo.has("key1") is False

        repo.put("key1", "value1", 1)
        assert repo.touch("key1", 60) is True
        time.sleep(1.1)
        assert repo.has("key1") is True

    def test_touch_nonexistent(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        assert repo.touch("nonexistent", 60) is False

    def test_prefix(self):
        store = ArrayStore()
        repo = CacheRepository(store, prefix="app:")
        repo.put("key1", "value1", 60)
        assert store.has("app:key1") is True

    def test_tags(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        tagged = repo.tags("users", "admin")
        tagged.put("user:1", {"name": "John"}, 60)
        assert tagged.get("user:1") == {"name": "John"}
        assert repo.get("tag:admin:users:user:1") == {"name": "John"}


class TestTaggedCache:
    """Tests for the TaggedCache."""

    def test_multiple_tags(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        tagged = repo.tags("tag1", "tag2")
        tagged.put("key1", "value1", 60)
        assert tagged.get("key1") == "value1"

    def test_chaining_tags(self):
        store = ArrayStore()
        repo = CacheRepository(store)
        tagged = repo.tags("tag1").tags("tag2")
        tagged.put("key1", "value1", 60)
        # Should have both tags
        assert "tag1" in str(tagged._tags)
        assert "tag2" in str(tagged._tags)


class TestCacheManager:
    """Tests for the CacheManager."""

    def test_default_driver(self):
        manager = CacheManager()
        manager.set_config({
            "default": "array",
            "stores": {
                "array": {"driver": "array"},
            }
        })
        repo = manager.store()
        assert isinstance(repo.get_store(), ArrayStore)

    def test_multiple_stores(self):
        manager = CacheManager()
        manager.set_config({
            "default": "array",
            "stores": {
                "array": {"driver": "array"},
                "file": {"driver": "file", "path": "/tmp/cache"},
            }
        })
        array_repo = manager.store("array")
        file_repo = manager.store("file")
        assert isinstance(array_repo.get_store(), ArrayStore)
        assert isinstance(file_repo.get_store(), FileStore)

    def test_caching_stores(self):
        manager = CacheManager()
        manager.set_config({
            "default": "array",
            "stores": {
                "array": {"driver": "array"},
            }
        })
        repo1 = manager.store("array")
        repo2 = manager.store("array")
        assert repo1 is repo2  # Should return cached instance

    def test_invalid_store(self):
        manager = CacheManager()
        manager.set_config({
            "default": "array",
            "stores": {
                "array": {"driver": "array"},
            }
        })
        with pytest.raises(ValueError):
            manager.store("nonexistent")


class TestLock:
    """Tests for the Lock class."""

    def test_acquire_release(self):
        store = ArrayStore()
        owner = generate_lock_owner()
        lock = Lock(store, "test-lock", owner, 10)

        assert lock.acquire() is True
        assert lock.is_owned() is True
        assert lock.release() is True
        assert lock.is_owned() is False

    def test_acquire_twice(self):
        store = ArrayStore()
        owner = generate_lock_owner()
        lock = Lock(store, "test-lock", owner, 10)

        assert lock.acquire() is True
        assert lock.acquire() is True  # Already owned

    def test_release_without_ownership(self):
        store = ArrayStore()
        owner = generate_lock_owner()
        lock = Lock(store, "test-lock", owner, 10)

        assert lock.release() is False

    def test_extend(self):
        store = ArrayStore()
        owner = generate_lock_owner()
        lock = Lock(store, "test-lock", owner, 10)

        lock.acquire()
        assert lock.extend(20) is True

    def test_context_manager(self):
        store = ArrayStore()
        owner = generate_lock_owner()

        with Lock(store, "test-lock", owner, 10) as lock:
            assert lock.is_owned() is True

        assert lock.is_owned() is False

    def test_block_timeout(self):
        store = ArrayStore()
        owner1 = generate_lock_owner()
        owner2 = generate_lock_owner()

        lock1 = Lock(store, "test-lock", owner1, 10)
        lock1.acquire()

        lock2 = Lock(store, "test-lock", owner2, 10)
        with pytest.raises(TimeoutError):
            with lock2.block(timeout=1):
                pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])