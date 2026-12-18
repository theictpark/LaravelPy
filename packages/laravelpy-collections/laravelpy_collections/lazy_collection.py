"""LazyCollection for memory-efficient processing of large datasets."""

from __future__ import annotations

from collections.abc import Iterator, Generator
from typing import Any, Callable
from dataclasses import dataclass
import itertools


@dataclass
class LazyCollection:
    """A lazy collection that only evaluates when needed.

    Unlike Collection which holds all items in memory, LazyCollection
    uses generators to process items one at a time.
    """

    generator: Generator | Iterator | Callable[[], Generator | Iterator]
    _cached_items: list | None = None

    def __post_init__(self):
        if callable(self.generator) and not isinstance(self.generator, (Generator, Iterator)):
            self.generator = self.generator()

    def __iter__(self) -> Iterator:
        if self._cached_items is not None:
            return iter(self._cached_items)
        return self.generator

    def __next__(self) -> Any:
        return next(self.__iter__())

    def __len__(self) -> int:
        """Note: this will consume the entire generator."""
        if self._cached_items is not None:
            return len(self._cached_items)
        self._cached_items = list(self.generator)
        return len(self._cached_items)

    def __bool__(self) -> bool:
        """Check if the collection has any items."""
        if self._cached_items is not None:
            return bool(self._cached_items)
        # Peek at the first item
        try:
            first = next(self.generator)
            self._cached_items = [first]
            # Re-create generator with cached first item
            def gen():
                yield first
                yield from self.generator
            self.generator = gen()
            return True
        except StopIteration:
            return False

    def to_collection(self) -> "Collection":
        """Convert to a regular Collection (eager evaluation)."""
        from laravelpy_collections.collection import Collection
        return Collection(self.all())

    def all(self) -> list:
        """Get all items (eager evaluation)."""
        if self._cached_items is not None:
            return self._cached_items
        self._cached_items = list(self.generator)
        return self._cached_items

    # =========================================================================
    # Lazy transformation methods (return new LazyCollection)
    # =========================================================================

    def map(self, callback: Callable[[Any], Any]) -> "LazyCollection":
        """Transform each item lazily."""
        def gen():
            for item in self:
                yield callback(item)
        return LazyCollection(gen())

    def filter(self, callback: Callable[[Any], bool]) -> "LazyCollection":
        """Filter items lazily."""
        def gen():
            for item in self:
                if callback(item):
                    yield item
        return LazyCollection(gen())

    def reject(self, callback: Callable[[Any], bool]) -> "LazyCollection":
        """Reject items lazily."""
        def gen():
            for item in self:
                if not callback(item):
                    yield item
        return LazyCollection(gen())

    def take(self, limit: int) -> "LazyCollection":
        """Take the first n items lazily."""
        def gen():
            for i, item in enumerate(self):
                if i >= limit:
                    break
                yield item
        return LazyCollection(gen())

    def skip(self, offset: int) -> "LazyCollection":
        """Skip the first n items lazily."""
        def gen():
            for i, item in enumerate(self):
                if i < offset:
                    continue
                yield item
        return LazyCollection(gen())

    def chunk(self, size: int) -> "LazyCollection":
        """Chunk items lazily."""
        def gen():
            chunk = []
            for item in self:
                chunk.append(item)
                if len(chunk) >= size:
                    yield chunk
                    chunk = []
            if chunk:
                yield chunk
        return LazyCollection(gen())

    def flatten(self, depth: int = 1) -> "LazyCollection":
        """Flatten a multi-dimensional collection lazily."""
        def _flatten(items, current_depth):
            if current_depth <= 0:
                for item in items:
                    yield item
                return
            for item in items:
                if isinstance(item, (list, tuple, LazyCollection)):
                    yield from _flatten(item, current_depth - 1)
                else:
                    yield item
        def gen():
            yield from _flatten(self, depth)
        return LazyCollection(gen())

    def unique(self, key: Callable[[Any], Any] | None = None) -> "LazyCollection":
        """Get unique items lazily."""
        def gen():
            seen = set()
            for item in self:
                k = key(item) if key else item
                if k not in seen:
                    seen.add(k)
                    yield item
        return LazyCollection(gen())

    # =========================================================================
    # Eager evaluation methods (return concrete values)
    # =========================================================================

    def reduce(self, callback: Callable[[Any, Any], Any], initial: Any = None) -> Any:
        """Reduce the collection to a single value."""
        if initial is None:
            iterator = iter(self)
            try:
                result = next(iterator)
            except StopIteration:
                return None
            for item in iterator:
                result = callback(result, item)
            return result
        result = initial
        for item in self:
            result = callback(result, item)
        return result

    def sum(self, key: Callable[[Any], float] | None = None) -> float:
        """Get the sum of the given values."""
        if key is None:
            return sum(self)
        return sum(key(item) for item in self)

    def average(self, key: Callable[[Any], float] | None = None) -> float:
        """Get the average of the given values."""
        items = list(self)
        if not items:
            return 0
        if key is None:
            return sum(items) / len(items)
        return sum(key(item) for item in items) / len(items)

    def avg(self, key: Callable[[Any], float] | None = None) -> float:
        """Alias for average."""
        return self.average(key)

    def min(self, key: Callable[[Any], Any] | None = None) -> Any:
        """Get the minimum value."""
        items = list(self)
        if not items:
            return None
        if key is None:
            return min(items)
        return min(items, key=key)

    def max(self, key: Callable[[Any], Any] | None = None) -> Any:
        """Get the maximum value."""
        items = list(self)
        if not items:
            return None
        if key is None:
            return max(items)
        return max(items, key=key)

    def count(self) -> int:
        """Count the number of items."""
        return sum(1 for _ in self)

    def first(self, callback: Callable[[Any], bool] | None = None, default: Any = None) -> Any:
        """Get the first item passing the callback."""
        if callback is None:
            for item in self:
                return item
            return default
        for item in self:
            if callback(item):
                return item
        return default

    def last(self, callback: Callable[[Any], bool] | None = None, default: Any = None) -> Any:
        """Get the last item passing the callback."""
        result = default
        if callback is None:
            for item in self:
                result = item
            return result
        for item in self:
            if callback(item):
                result = item
        return result

    def contains(self, value: Any) -> bool:
        """Check if the collection contains the given value."""
        for item in self:
            if item == value:
                return True
        return False

    def each(self, callback: Callable[[Any], Any]) -> "LazyCollection":
        """Execute a callback over each item."""
        for item in self:
            callback(item)
        return self

    def tap(self, callback: Callable[["LazyCollection"], Any]) -> "LazyCollection":
        """Pass the collection to the callback and return the collection."""
        callback(self)
        return self

    def pipe(self, callback: Callable[["LazyCollection"], Any]) -> Any:
        """Pass the collection to the callback and return the result."""
        return callback(self)

    # =========================================================================
    # Static factory methods
    # =========================================================================

    @classmethod
    def make(cls, generator: Generator | Iterator | Callable) -> "LazyCollection":
        """Create a new LazyCollection."""
        return cls(generator)

    @classmethod
    def times(cls, number: int, callback: Callable[[int], Any] | None = None) -> "LazyCollection":
        """Create a lazy collection by invoking the callback."""
        def gen():
            for i in range(number):
                yield callback(i) if callback else i
        return cls(gen())

    @classmethod
    def range(cls, start: int, end: int | None = None, step: int = 1) -> "LazyCollection":
        """Create a lazy collection with a range of numbers."""
        if end is None:
            end = start
            start = 0
        return cls(iter(range(start, end, step)))

    @classmethod
    def from_iterable(cls, iterable: Iterator | Generator | list | tuple) -> "LazyCollection":
        """Create a LazyCollection from any iterable."""
        if isinstance(iterable, (list, tuple)):
            return cls(iter(iterable))
        return cls(iterable)