"""laravelpy-collections: Full Laravel Collection API, LazyCollection, higher-order operations."""

from laravelpy_collections.collection import Collection
from laravelpy_collections.lazy_collection import LazyCollection
from laravelpy_collections.higher_order import HigherOrderProxy

__all__ = [
    "Collection",
    "LazyCollection",
    "HigherOrderProxy",
    "collect",
]

__version__ = "0.1.0"


def collect(items: list | tuple | set | dict | None = None) -> Collection:
    """Create a new Collection instance."""
    return Collection(items)