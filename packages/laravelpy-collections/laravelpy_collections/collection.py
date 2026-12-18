"""Collection class with full Laravel-style API."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Any, Callable
from dataclasses import dataclass
import json

from laravelpy_collections.higher_order import HigherOrderProxy


@dataclass
class Collection:
    """A fluent, convenient wrapper for working with arrays of data.

    This class provides a fluent interface for working with arrays,
    similar to Laravel's Collection class.
    """

    items: list = None

    def __post_init__(self):
        if self.items is None:
            self.items = []
        elif not isinstance(self.items, list):
            self.items = list(self.items)

    def __iter__(self) -> Iterator:
        return iter(self.items)

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, key: int | slice) -> Any:
        return self.items[key]

    def __setitem__(self, key: int, value: Any) -> None:
        self.items[key] = value

    def __delitem__(self, key: int) -> None:
        del self.items[key]

    def __contains__(self, item: Any) -> bool:
        return item in self.items

    def __bool__(self) -> bool:
        return bool(self.items)

    def __repr__(self) -> str:
        return f"Collection({self.items})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Collection):
            return self.items == other.items
        if isinstance(other, list):
            return self.items == other
        return False

    # =========================================================================
    # Static factory methods
    # =========================================================================

    @classmethod
    def make(cls, items: list | None = None) -> "Collection":
        """Create a new Collection instance."""
        return cls(items)

    @classmethod
    def wrap(cls, value: Any) -> "Collection":
        """Wrap the given value in a collection."""
        if value is None:
            return cls()
        if isinstance(value, Collection):
            return value
        if isinstance(value, (list, tuple, set)):
            return cls(list(value))
        return cls([value])

    @classmethod
    def times(cls, number: int, callback: Callable[[int], Any] | None = None) -> "Collection":
        """Create a collection by invoking the callback a given amount of times."""
        if callback is None:
            return cls(list(range(number)))
        return cls([callback(i) for i in range(number)])

    @classmethod
    def range(cls, start: int, end: int | None = None, step: int = 1) -> "Collection":
        """Create a collection with a range of numbers."""
        if end is None:
            end = start
            start = 0
        return cls(list(range(start, end, step)))

    # =========================================================================
    # Basic operations
    # =========================================================================

    def all(self) -> list:
        """Get all items in the collection."""
        return self.items

    def to_list(self) -> list:
        """Alias for all()."""
        return self.items

    def to_array(self) -> list:
        """Alias for all()."""
        return self.items

    def to_json(self, **kwargs) -> str:
        """Convert the collection to JSON."""
        return json.dumps(self.items, **kwargs)

    def count(self) -> int:
        """Get the number of items in the collection."""
        return len(self.items)

    def is_empty(self) -> bool:
        """Check if the collection is empty."""
        return len(self.items) == 0

    def is_not_empty(self) -> bool:
        """Check if the collection is not empty."""
        return len(self.items) > 0

    # =========================================================================
    # Adding items
    # =========================================================================

    def push(self, value: Any) -> "Collection":
        """Push an item onto the end of the collection."""
        self.items.append(value)
        return self

    def put(self, key: int, value: Any) -> "Collection":
        """Put an item in the collection by key."""
        while len(self.items) <= key:
            self.items.append(None)
        self.items[key] = value
        return self

    def prepend(self, value: Any, key: int | None = None) -> "Collection":
        """Prepend an item to the collection."""
        if key is not None:
            self.items.insert(key, value)
        else:
            self.items.insert(0, value)
        return self

    def unshift(self, value: Any) -> "Collection":
        """Alias for prepend."""
        return self.prepend(value)

    def merge(self, items: list | "Collection") -> "Collection":
        """Merge the given items into the collection."""
        if isinstance(items, Collection):
            items = items.items
        new_items = self.items + items
        return Collection(new_items)

    def concat(self, items: list | "Collection") -> "Collection":
        """Alias for merge."""
        return self.merge(items)

    # =========================================================================
    # Removing items
    # =========================================================================

    def pop(self) -> Any | None:
        """Get and remove the last item from the collection."""
        if not self.items:
            return None
        return self.items.pop()

    def shift(self) -> Any | None:
        """Get and remove the first item from the collection."""
        if not self.items:
            return None
        return self.items.pop(0)

    def pull(self, key: int, default: Any = None) -> Any:
        """Get and remove an item from the collection by key."""
        try:
            return self.items.pop(key)
        except IndexError:
            return default

    def forget(self, *keys: int) -> "Collection":
        """Remove items from the collection by keys."""
        for key in sorted(keys, reverse=True):
            try:
                del self.items[key]
            except IndexError:
                pass
        return self

    def except_keys(self, *keys: int) -> "Collection":
        """Get all items except for the specified keys."""
        return Collection([item for i, item in enumerate(self.items) if i not in keys])

    def only_keys(self, *keys: int) -> "Collection":
        """Get only the specified keys from the collection."""
        return Collection([self.items[i] for i in keys if 0 <= i < len(self.items)])

    # =========================================================================
    # Transformation
    # =========================================================================

    def map(self, callback: Callable[[Any, int], Any]) -> "Collection":
        """Transform each item in the collection using the callback."""
        return Collection([callback(item, i) for i, item in enumerate(self.items)])

    def map_with_keys(self, callback: Callable[[Any, int], tuple[Any, Any]]) -> "Collection":
        """Transform each item in the collection using the callback, preserving keys."""
        result = []
        for i, item in enumerate(self.items):
            key, value = callback(item, i)
            result.append((key, value))
        return Collection(result)

    def map_spread(self, callback: Callable[..., Any]) -> "Collection":
        """Transform each item in the collection by spreading the item's values into the callback."""
        return Collection([callback(*item) if isinstance(item, (list, tuple)) else callback(item) for item in self.items])

    def transform(self, callback: Callable[[Any, int], Any]) -> "Collection":
        """Transform the collection in place."""
        self.items = [callback(item, i) for i, item in enumerate(self.items)]
        return self

    def filter(self, callback: Callable[[Any, int], bool] | None = None) -> "Collection":
        """Filter the collection using the callback."""
        if callback is None:
            return Collection([item for item in self.items if item])
        return Collection([item for i, item in enumerate(self.items) if callback(item, i)])

    def reject(self, callback: Callable[[Any, int], bool]) -> "Collection":
        """Filter the collection using the inverse of the callback."""
        return Collection([item for i, item in enumerate(self.items) if not callback(item, i)])

    def partition(self, callback: Callable[[Any, int], bool]) -> tuple["Collection", "Collection"]:
        """Partition the collection into two collections using the callback."""
        passed = []
        failed = []
        for i, item in enumerate(self.items):
            if callback(item, i):
                passed.append(item)
            else:
                failed.append(item)
        return Collection(passed), Collection(failed)

    def each(self, callback: Callable[[Any, int], Any]) -> "Collection":
        """Execute a callback over each item."""
        for i, item in enumerate(self.items):
            callback(item, i)
        return self

    def each_spread(self, callback: Callable[..., Any]) -> "Collection":
        """Execute a callback over each item, spreading the item's values."""
        for item in self.items:
            if isinstance(item, (list, tuple)):
                callback(*item)
            else:
                callback(item)
        return self

    def tap(self, callback: Callable[["Collection"], Any]) -> "Collection":
        """Pass the collection to the callback and return the collection."""
        callback(self)
        return self

    def pipe(self, callback: Callable[["Collection"], Any]) -> Any:
        """Pass the collection to the callback and return the result."""
        return callback(self)

    def pipe_into(self, callback: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """Pipe the collection into the given callback with additional arguments."""
        return callback(self, *args, **kwargs)

    # =========================================================================
    # Reducing
    # =========================================================================

    def reduce(self, callback: Callable[[Any, Any, int], Any], initial: Any = None) -> Any:
        """Reduce the collection to a single value."""
        if initial is None:
            if not self.items:
                return None
            result = self.items[0]
            for i, item in enumerate(self.items[1:], 1):
                result = callback(result, item, i)
            return result
        result = initial
        for i, item in enumerate(self.items):
            result = callback(result, item, i)
        return result

    def sum(self, key: str | Callable | None = None) -> float:
        """Get the sum of the given values."""
        if key is None:
            return sum(self.items)
        if callable(key):
            return sum(key(item) for item in self.items)
        return sum(item.get(key, 0) if isinstance(item, dict) else getattr(item, key, 0) for item in self.items)

    def average(self, key: str | Callable | None = None) -> float:
        """Get the average of the given values."""
        if self.is_empty():
            return 0
        return self.sum(key) / len(self.items)

    def avg(self, key: str | Callable | None = None) -> float:
        """Alias for average."""
        return self.average(key)

    def median(self, key: str | Callable | None = None) -> float:
        """Get the median of the given values."""
        values = self._get_values(key)
        if not values:
            return 0
        sorted_values = sorted(values)
        n = len(sorted_values)
        if n % 2 == 0:
            return (sorted_values[n // 2 - 1] + sorted_values[n // 2]) / 2
        return sorted_values[n // 2]

    def mode(self, key: str | Callable | None = None) -> Any:
        """Get the mode of the given values."""
        from collections import Counter
        values = self._get_values(key)
        if not values:
            return None
        counter = Counter(values)
        return counter.most_common(1)[0][0]

    def min(self, key: str | Callable | None = None) -> Any:
        """Get the minimum value."""
        if self.is_empty():
            return None
        values = self._get_values(key)
        return min(values)

    def max(self, key: str | Callable | None = None) -> Any:
        """Get the maximum value."""
        if self.is_empty():
            return None
        values = self._get_values(key)
        return max(values)

    def _get_values(self, key: str | Callable | None = None) -> list:
        if key is None:
            return self.items
        if callable(key):
            return [key(item) for item in self.items]
        return [item.get(key, 0) if isinstance(item, dict) else getattr(item, key, 0) for item in self.items]

    # =========================================================================
    # Searching
    # =========================================================================

    def contains(self, key: Any, value: Any = None) -> bool:
        """Check if the collection contains the given item."""
        if value is None:
            return key in self.items
        if callable(key):
            return any(key(item) for item in self.items)
        for item in self.items:
            if isinstance(item, dict):
                if item.get(key) == value:
                    return True
            elif hasattr(item, key):
                if getattr(item, key) == value:
                    return True
        return False

    def has(self, key: Any) -> bool:
        """Alias for contains."""
        return self.contains(key)

    def contains_strict(self, key: Any, value: Any = None) -> bool:
        """Check if the collection contains the given item using strict comparison."""
        if value is None:
            return key in self.items
        for item in self.items:
            if isinstance(item, dict):
                if item.get(key) is value:
                    return True
            elif hasattr(item, key):
                if getattr(item, key) is value:
                    return True
        return False

    def search(self, value: Any, strict: bool = False) -> int | None:
        """Search the collection for a given value and return the key if found."""
        if callable(value):
            for i, item in enumerate(self.items):
                if value(item):
                    return i
        else:
            for i, item in enumerate(self.items):
                if strict:
                    if item is value:
                        return i
                else:
                    if item == value:
                        return i
        return None

    def first(self, callback: Callable[[Any, int], bool] | None = None, default: Any = None) -> Any:
        """Get the first item in the collection passing the callback."""
        if callback is None:
            return self.items[0] if self.items else default
        for i, item in enumerate(self.items):
            if callback(item, i):
                return item
        return default

    def last(self, callback: Callable[[Any, int], bool] | None = None, default: Any = None) -> Any:
        """Get the last item in the collection passing the callback."""
        if callback is None:
            return self.items[-1] if self.items else default
        for i in range(len(self.items) - 1, -1, -1):
            if callback(self.items[i], i):
                return self.items[i]
        return default

    def first_where(self, key: str, operator: str, value: Any = None) -> Any:
        """Get the first item matching the given key/value pair."""
        if value is None:
            value = operator
            operator = "=="
        ops = {
            "==": lambda a, b: a == b,
            "!=": lambda a, b: a != b,
            "<": lambda a, b: a < b,
            ">": lambda a, b: a > b,
            "<=": lambda a, b: a <= b,
            ">=": lambda a, b: a >= b,
            "===": lambda a, b: a is b,
            "!==": lambda a, b: a is not b,
        }
        op = ops.get(operator, ops["=="])
        for item in self.items:
            item_value = item.get(key) if isinstance(item, dict) else getattr(item, key, None)
            if op(item_value, value):
                return item
        return None

    def first_or_fail(self, callback: Callable[[Any, int], bool] | None = None) -> Any:
        """Get the first item or throw an exception."""
        result = self.first(callback)
        if result is None:
            raise ValueError("No item found")
        return result

    def sole(self, callback: Callable[[Any, int], bool] | None = None) -> Any:
        """Get the only item matching the callback."""
        if callback is None:
            if len(self.items) == 1:
                return self.items[0]
            raise ValueError(f"Expected exactly 1 item, got {len(self.items)}")
        matches = [item for i, item in enumerate(self.items) if callback(item, i)]
        if len(matches) == 1:
            return matches[0]
        raise ValueError(f"Expected exactly 1 match, got {len(matches)}")

    # =========================================================================
    # Grouping
    # =========================================================================

    def group_by(self, key: str | Callable[[Any], Any]) -> "Collection":
        """Group the collection's items by the given key."""
        from collections import defaultdict
        groups = defaultdict(list)
        if callable(key):
            for item in self.items:
                groups[key(item)].append(item)
        else:
            for item in self.items:
                value = item.get(key) if isinstance(item, dict) else getattr(item, key, None)
                groups[value].append(item)
        return Collection({k: Collection(v) for k, v in groups.items()})

    def key_by(self, key: str | Callable[[Any], Any]) -> "Collection":
        """Key the collection's items by the given key."""
        result = {}
        if callable(key):
            for item in self.items:
                result[key(item)] = item
        else:
            for item in self.items:
                value = item.get(key) if isinstance(item, dict) else getattr(item, key, None)
                result[value] = item
        return Collection(result)

    # =========================================================================
    # Sorting
    # =========================================================================

    def sort_by(self, key: str | Callable[[Any], Any] | None = None, reverse: bool = False) -> "Collection":
        """Sort the collection by the given key."""
        if key is None:
            return Collection(sorted(self.items, reverse=reverse))
        if callable(key):
            return Collection(sorted(self.items, key=key, reverse=reverse))
        return Collection(sorted(self.items, key=lambda x: x.get(key) if isinstance(x, dict) else getattr(x, key, None), reverse=reverse))

    def sort_by_desc(self, key: str | Callable[[Any], Any] | None = None) -> "Collection":
        """Sort the collection by the given key in descending order."""
        return self.sort_by(key, reverse=True)

    def sort_keys(self, reverse: bool = False) -> "Collection":
        """Sort the collection by keys."""
        if isinstance(self.items, dict):
            return Collection({k: self.items[k] for k in sorted(self.items.keys(), reverse=reverse)})
        return self

    def sort_keys_desc(self) -> "Collection":
        """Sort the collection by keys in descending order."""
        return self.sort_keys(reverse=True)

    def shuffle(self, seed: int | None = None) -> "Collection":
        """Shuffle the collection."""
        import random
        if seed is not None:
            random.seed(seed)
        items = self.items.copy()
        random.shuffle(items)
        return Collection(items)

    def reverse(self) -> "Collection":
        """Reverse the order of items in the collection."""
        return Collection(list(reversed(self.items)))

    # =========================================================================
    # Plucking
    # =========================================================================

    def pluck(self, value: str, key: str | None = None) -> "Collection":
        """Retrieve all of the values for a given key."""
        if key is None:
            return Collection([item.get(value) if isinstance(item, dict) else getattr(item, value, None) for item in self.items])
        return Collection({item.get(key) if isinstance(item, dict) else getattr(item, key, None): item.get(value) if isinstance(item, dict) else getattr(item, value, None) for item in self.items})

    def keys(self) -> "Collection":
        """Get the keys of the collection."""
        return Collection(list(range(len(self.items)))) if isinstance(self.items, list) else Collection(list(self.items.keys()))

    def values(self) -> "Collection":
        """Get the values of the collection (reset keys)."""
        return Collection(list(self.items.values()) if isinstance(self.items, dict) else self.items)

    # =========================================================================
    # Flattening
    # =========================================================================

    def flatten(self, depth: int = 1) -> "Collection":
        """Flatten a multi-dimensional collection."""
        def _flatten(items: list, current_depth: int) -> list:
            if current_depth <= 0:
                return items
            result = []
            for item in items:
                if isinstance(item, (list, tuple, Collection)):
                    result.extend(_flatten(list(item) if isinstance(item, Collection) else item, current_depth - 1))
                else:
                    result.append(item)
            return result
        return Collection(_flatten(self.items, depth))

    def collapse(self) -> "Collection":
        """Collapse a collection of arrays into a single collection."""
        result = []
        for item in self.items:
            if isinstance(item, (list, tuple, Collection)):
                result.extend(list(item) if isinstance(item, Collection) else item)
        return Collection(result)

    # =========================================================================
    # Uniqueness
    # =========================================================================

    def unique(self, key: str | Callable[[Any], Any] | None = None) -> "Collection":
        """Return unique items in the collection."""
        seen = set()
        result = []
        if key is None:
            for item in self.items:
                if item not in seen:
                    seen.add(item)
                    result.append(item)
        elif callable(key):
            for item in self.items:
                k = key(item)
                if k not in seen:
                    seen.add(k)
                    result.append(item)
        else:
            for item in self.items:
                k = item.get(key) if isinstance(item, dict) else getattr(item, key, None)
                if k not in seen:
                    seen.add(k)
                    result.append(item)
        return Collection(result)

    def unique_strict(self, key: str | Callable[[Any], Any] | None = None) -> "Collection":
        """Return unique items in the collection using strict comparison."""
        return self.unique(key)

    def duplicates(self, key: str | Callable[[Any], Any] | None = None) -> "Collection":
        """Get the duplicate items in the collection."""
        seen = set()
        duplicates = []
        if key is None:
            for item in self.items:
                if item in seen:
                    duplicates.append(item)
                else:
                    seen.add(item)
        elif callable(key):
            for item in self.items:
                k = key(item)
                if k in seen:
                    duplicates.append(item)
                else:
                    seen.add(k)
        else:
            for item in self.items:
                k = item.get(key) if isinstance(item, dict) else getattr(item, key, None)
                if k in seen:
                    duplicates.append(item)
                else:
                    seen.add(k)
        return Collection(duplicates)

    # =========================================================================
    # Slicing
    # =========================================================================

    def slice(self, offset: int, length: int | None = None) -> "Collection":
        """Slice the collection."""
        if length is None:
            return Collection(self.items[offset:])
        return Collection(self.items[offset:offset + length])

    def take(self, limit: int) -> "Collection":
        """Take the first or last {limit} items."""
        if limit >= 0:
            return Collection(self.items[:limit])
        return Collection(self.items[limit:])

    def skip(self, offset: int) -> "Collection":
        """Skip the first {offset} items."""
        return Collection(self.items[offset:])

    def chunk(self, size: int) -> "Collection":
        """Break the collection into chunks of the given size."""
        if size <= 0:
            return Collection([])
        chunks = [self.items[i:i + size] for i in range(0, len(self.items), size)]
        return Collection(chunks)

    def split(self, number: int) -> "Collection":
        """Split the collection into the given number of groups."""
        if number <= 0:
            return Collection([])
        per_group = (len(self.items) + number - 1) // number
        return self.chunk(per_group)

    # =========================================================================
    # Combining
    # =========================================================================

    def zip(self, *items: list | "Collection") -> "Collection":
        """Zip the collection together with one or more arrays."""
        arrays = [[i for i in item] if isinstance(item, Collection) else list(item) for item in items]
        zipped = list(zip(self.items, *arrays))
        return Collection(zipped)

    def combine(self, values: list | "Collection") -> "Collection":
        """Combine the collection with another array as values."""
        if isinstance(values, Collection):
            values = values.items
        return Collection(dict(zip(self.items, values)))

    # =========================================================================
    # Checking
    # =========================================================================

    def is_empty(self) -> bool:
        """Check if the collection is empty."""
        return len(self.items) == 0

    def is_not_empty(self) -> bool:
        """Check if the collection is not empty."""
        return len(self.items) > 0

    def every(self, callback: Callable[[Any, int], bool]) -> bool:
        """Check if all items pass the given truth test."""
        return all(callback(item, i) for i, item in enumerate(self.items))

    def some(self, callback: Callable[[Any, int], bool]) -> bool:
        """Check if any item passes the given truth test."""
        return any(callback(item, i) for i, item in enumerate(self.items))

    # =========================================================================
    # Higher-order operations
    # =========================================================================

    def __getattr__(self, name: str) -> HigherOrderProxy:
        """Enable higher-order operations."""
        return HigherOrderProxy(self, name)

    # =========================================================================
    # Serialization
    # =========================================================================

    def to_dict(self) -> dict:
        """Convert the collection to a dictionary."""
        if isinstance(self.items, dict):
            return dict(self.items)
        return dict(enumerate(self.items))

    def to_json(self, **kwargs) -> str:
        """Convert the collection to JSON."""
        return json.dumps(self.to_dict(), **kwargs)

    # =========================================================================
    # Debugging
    # =========================================================================

    def dump(self) -> "Collection":
        """Dump the collection and return it."""
        print(self.items)
        return self

    def dd(self) -> None:
        """Dump the collection and stop execution."""
        print(self.items)
        import sys
        sys.exit(1)

    # =========================================================================
    # Lazy collection conversion
    # =========================================================================

    def lazy(self) -> "LazyCollection":
        """Convert to a LazyCollection."""
        from laravelpy_collections.lazy_collection import LazyCollection
        return LazyCollection(iter(self.items))