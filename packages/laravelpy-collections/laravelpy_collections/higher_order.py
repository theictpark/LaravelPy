"""Higher-order proxy for Collection."""

from __future__ import annotations

from typing import Any, Callable
from dataclasses import dataclass


@dataclass
class HigherOrderProxy:
    """Proxy for higher-order collection operations.

    Allows calling methods on each item in the collection,
    e.g., collection.each().method() or collection.map().property
    """

    collection: "Collection"
    method_name: str

    def __call__(self, *args: Any, **kwargs: Any) -> "Collection":
        """Call the method on each item."""
        return self.collection.map(lambda item: getattr(item, self.method_name)(*args, **kwargs))

    def __getattr__(self, name: str) -> "HigherOrderProxy":
        """Chain property access."""
        return HigherOrderProxy(self.collection, f"{self.method_name}.{name}")

    def __getitem__(self, key: Any) -> "Collection":
        """Access item by key/index on each item."""
        return self.collection.map(lambda item: item[key])

    def __setitem__(self, key: Any, value: Any) -> "Collection":
        """Set item by key/index on each item."""
        return self.collection.map(lambda item: item.__setitem__(key, value) or item)

    def __delitem__(self, key: Any) -> "Collection":
        """Delete item by key/index on each item."""
        return self.collection.map(lambda item: item.__delitem__(key) or item)