"""LaravelPy Eloquent Relationships."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Type, Union, TYPE_CHECKING
import copy

# Local imports
import sys
import os
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from .query import QueryBuilder, Expression

if TYPE_CHECKING:
    from .eloquent import Model, Collection


class Relationship:
    """Base relationship class."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        foreign_key: Optional[str] = None,
        local_key: Optional[str] = None,
    ) -> None:
        self.parent = parent
        self.related = related
        self.foreign_key = foreign_key
        self.local_key = local_key
        self._query: Optional[QueryBuilder] = None

    def get_related(self) -> Type["Model"]:
        return self.related

    def get_parent(self) -> "Model":
        return self.parent

    def get_query(self) -> QueryBuilder:
        """Get the base query for this relationship."""
        if self._query is None:
            self._query = self.related.query()
        return self._query

    def add_constraints(self) -> None:
        """Add relationship constraints to the query."""
        pass

    def get_results(self) -> Any:
        """Get the relationship results."""
        self.add_constraints()
        return self.get_query().get()

    def init_relation(self, models: List["Model"], relation: str) -> List["Model"]:
        """Initialize the relationship on models."""
        for model in models:
            model._relations[relation] = None
        return models

    def match(self, models: List["Model"], results: List["Model"], relation: str) -> List["Model"]:
        """Match results to models."""
        return models


class HasOne(Relationship):
    """HasOne relationship."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        foreign_key: Optional[str] = None,
        local_key: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related, foreign_key, local_key)
        self.foreign_key = foreign_key or f"{parent.__class__.__name__.lower()}_id"
        self.local_key = local_key or parent.get_key_name()

    def add_constraints(self) -> None:
        query = self.get_query()
        query.where(self.foreign_key, self.parent.get_attribute(self.local_key))

    def get_results(self) -> Optional["Model"]:
        self.add_constraints()
        return self.get_query().first()

    def match(self, models: List["Model"], results: List["Model"], relation: str) -> List["Model"]:
        # Build dictionary of results keyed by foreign key
        dictionary = {}
        for result in results:
            key = getattr(result, self.foreign_key)
            if key not in dictionary:
                dictionary[key] = result

        # Match to parent models
        for model in models:
            key = model.get_attribute(self.local_key)
            if key in dictionary:
                model._relations[relation] = dictionary[key]

        return models


class HasMany(Relationship):
    """HasMany relationship."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        foreign_key: Optional[str] = None,
        local_key: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related, foreign_key, local_key)
        self.foreign_key = foreign_key or f"{parent.__class__.__name__.lower()}_id"
        self.local_key = local_key or parent.get_key_name()

    def add_constraints(self) -> None:
        query = self.get_query()
        query.where(self.foreign_key, self.parent.get_attribute(self.local_key))

    def get_results(self) -> Collection:
        self.add_constraints()
        results = self.get_query().get()
        return Collection([self.related._hydrate(r) for r in results])

    def match(self, models: List["Model"], results: List["Model"], relation: str) -> List["Model"]:
        # Build dictionary of results keyed by foreign key
        dictionary = {}
        for result in results:
            key = getattr(result, self.foreign_key)
            if key not in dictionary:
                dictionary[key] = []
            dictionary[key].append(result)

        # Match to parent models
        for model in models:
            key = model.get_attribute(self.local_key)
            if key in dictionary:
                model._relations[relation] = Collection(dictionary[key])

        return models


class BelongsTo(Relationship):
    """BelongsTo relationship."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        foreign_key: Optional[str] = None,
        owner_key: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related, foreign_key, owner_key)
        self.foreign_key = foreign_key or f"{related.__name__.lower()}_id"
        self.owner_key = owner_key or related().get_key_name()

    def add_constraints(self) -> None:
        query = self.get_query()
        query.where(self.owner_key, self.parent.get_attribute(self.foreign_key))

    def get_results(self) -> Optional["Model"]:
        self.add_constraints()
        return self.get_query().first()

    def match(self, models: List["Model"], results: List["Model"], relation: str) -> List["Model"]:
        # Build dictionary of results keyed by owner key
        dictionary = {}
        for result in results:
            key = getattr(result, self.owner_key)
            dictionary[key] = result

        # Match to parent models
        for model in models:
            key = model.get_attribute(self.foreign_key)
            if key in dictionary:
                model._relations[relation] = dictionary[key]

        return models


class BelongsToMany(Relationship):
    """BelongsToMany relationship."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        table: Optional[str] = None,
        foreign_key: Optional[str] = None,
        related_key: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related)
        self.table = table or self._guess_pivot_table()
        self.foreign_key = foreign_key or f"{parent.__class__.__name__.lower()}_id"
        self.related_key = related_key or f"{related.__name__.lower()}_id"
        self._pivot_columns: List[str] = []
        self._where_pivot: List[Dict[str, Any]] = []
        self._where_pivot_in: List[Dict[str, Any]] = []
        self._with_pivot: List[str] = []

    def _guess_pivot_table(self) -> str:
        """Guess the pivot table name."""
        parent_table = self.parent.get_table()
        related_table = self.related().get_table()
        tables = sorted([parent_table, related_table])
        return f"{tables[0]}_{tables[1]}"

    def get_query(self) -> QueryBuilder:
        """Get the relationship query with pivot table join."""
        if self._query is None:
            query = self.related.query()
            query.from_(self.table)
            query.join(
                self.related().get_table(),
                f"{self.related().get_table()}.{self.related().get_key_name()}",
                "=",
                f"{self.table}.{self.related_key}"
            )
            query.where(f"{self.table}.{self.foreign_key}", self.parent.get_attribute(self.parent.get_key_name()))
            self._query = query
        return self._query

    def add_constraints(self) -> None:
        # Constraints are added in get_query
        pass

    def get_results(self) -> Collection:
        query = self.get_query()

        # Select pivot columns if requested
        if self._with_pivot:
            select_columns = [f"{self.related().get_table()}.*"]
            for column in self._with_pivot:
                select_columns.append(f"{self.table}.{column}")
            query.select(*select_columns)

        # Add where pivot constraints
        for where in self._where_pivot:
            query.where(f"{self.table}.{where['column']}", where['operator'], where['value'])

        for where in self._where_pivot_in:
            query.where_in(f"{self.table}.{where['column']}", where['values'])

        results = query.get()
        return Collection([self.related._hydrate(r) for r in results])

    def match(self, models: List["Model"], results: List["Model"], relation: str) -> List["Model"]:
        # Build dictionary keyed by foreign key
        dictionary = {}
        for result in results:
            key = getattr(result, f"pivot_{self.foreign_key}", None)
            if key is None:
                # Try to get from pivot data
                key = result._pivot.get(self.foreign_key) if hasattr(result, '_pivot') else None
            if key is not None:
                if key not in dictionary:
                    dictionary[key] = []
                dictionary[key].append(result)

        for model in models:
            key = model.get_key()
            if key in dictionary:
                model._relations[relation] = Collection(dictionary[key])

        return models

    def with_pivot(self, *columns: str) -> "BelongsToMany":
        """Specify additional pivot columns to retrieve."""
        self._with_pivot.extend(columns)
        return self

    def where_pivot(self, column: str, operator: str, value: Any) -> "BelongsToMany":
        """Add a where clause for pivot table."""
        self._where_pivot.append({"column": column, "operator": operator, "value": value})
        return self

    def where_pivot_in(self, column: str, values: List[Any]) -> "BelongsToMany":
        """Add a where in clause for pivot table."""
        self._where_pivot_in.append({"column": column, "values": values})
        return self

    def where_pivot_not_in(self, column: str, values: List[Any]) -> "BelongsToMany":
        """Add a where not in clause for pivot table."""
        self._where_pivot_in.append({"column": column, "values": values, "not": True})
        return self

    def attach(self, id: Union[int, List[int], Dict[str, Any]], sync: bool = False) -> None:
        """Attach related models."""
        if not isinstance(id, list):
            id = [id]

        # Get existing pivot records if sync
        if sync:
            # Would need to delete existing
            pass

        pivot_data = []
        for item in id:
            if isinstance(item, dict):
                pivot_data.append(item)
            else:
                pivot_data.append({
                    self.foreign_key: self.parent.get_key(),
                    self.related_key: item,
                })

        # Insert pivot records
        connection = self.parent.get_connection()
        query = connection.table(self.table)
        query.insert(pivot_data)

    def detach(self, ids: Optional[Union[int, List[int]]] = None) -> int:
        """Detach related models."""
        connection = self.parent.get_connection()
        query = connection.table(self.table)
        query.where(self.foreign_key, self.parent.get_key())

        if ids is not None:
            if not isinstance(ids, list):
                ids = [ids]
            query.where_in(self.related_key, ids)

        return query.delete()

    def sync(self, ids: List[Union[int, Dict[str, Any]]]) -> Dict[str, List[int]]:
        """Sync related models."""
        # Get currently attached IDs
        current_ids = self.get_results().pluck(self.related().get_key_name())

        # Convert to list if needed
        if not isinstance(ids, list):
            ids = [ids]

        # Separate new and existing
        new_ids = []
        existing_ids = []
        pivot_data = {}

        for item in ids:
            if isinstance(item, dict):
                item_id = list(item.values())[0]  # Get first value
                if item_id in current_ids:
                    existing_ids.append(item_id)
                    pivot_data[item_id] = item
                else:
                    new_ids.append(item_id)
                    pivot_data[item_id] = item
            else:
                if item in current_ids:
                    existing_ids.append(item)
                else:
                    new_ids.append(item)

        # Determine detached
        detached = [id for id in current_ids if id not in existing_ids]

        # Detach removed
        if detached:
            self.detach(detached)

        # Attach new
        if new_ids:
            attach_data = []
            for id in new_ids:
                data = {self.foreign_key: self.parent.get_key(), self.related_key: id}
                if id in pivot_data:
                    data.update(pivot_data[id])
                attach_data.append(data)

            connection = self.parent.get_connection()
            connection.table(self.table).insert(attach_data)

        return {
            "attached": new_ids,
            "detached": detached,
            "updated": existing_ids,
        }


class MorphTo(Relationship):
    """MorphTo relationship (polymorphic inverse)."""

    def __init__(
        self,
        parent: "Model",
        name: str,
        type: Optional[str] = None,
        id: Optional[str] = None,
    ) -> None:
        super().__init__(parent, Model)  # Related is dynamic
        self.name = name
        self.type = type or f"{name}_type"
        self.id = id or f"{name}_id"
        self._morph_map: Dict[str, Type["Model"]] = {}

    def morph_map(self, map: Dict[str, Type["Model"]]) -> "MorphTo":
        """Set the morph map."""
        self._morph_map = map
        return self

    def get_query(self) -> Optional[QueryBuilder]:
        """Get the query for the morph type."""
        morph_type = self.parent.get_attribute(self.type)
        morph_id = self.parent.get_attribute(self.id)

        if not morph_type or not morph_id:
            return None

        # Resolve model class from morph type
        model_class = self._morph_map.get(morph_type)
        if not model_class:
            # Try to resolve from class name
            try:
                model_class = globals().get(morph_type)
            except Exception:
                return None

        if not model_class:
            return None

        query = model_class.query()
        query.where(model_class().get_key_name(), morph_id)
        return query

    def get_results(self) -> Optional["Model"]:
        query = self.get_query()
        if query:
            return query.first()
        return None

    def match(self, models: List["Model"], results: List["Model"], relation: str) -> List["Model"]:
        # Group results by type/id
        dictionary = {}
        for result in results:
            if hasattr(result, '_morph_type') and hasattr(result, '_morph_id'):
                key = f"{result._morph_type}:{result._morph_id}"
                dictionary[key] = result

        for model in models:
            morph_type = model.get_attribute(self.type)
            morph_id = model.get_attribute(self.id)
            if morph_type and morph_id:
                key = f"{morph_type}:{morph_id}"
                if key in dictionary:
                    model._relations[relation] = dictionary[key]

        return models


class MorphOne(Relationship):
    """MorphOne relationship (polymorphic one-to-one)."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        name: str,
        type: Optional[str] = None,
        id: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related)
        self.name = name
        self.type = type or f"{name}_type"
        self.id = id or f"{name}_id"
        self.local_key = parent.get_key_name()

    def add_constraints(self) -> None:
        query = self.get_query()
        query.where(self.type, self.parent.__class__.__name__)
        query.where(self.id, self.parent.get_key())

    def get_results(self) -> Optional["Model"]:
        self.add_constraints()
        return self.get_query().first()


class MorphMany(Relationship):
    """MorphMany relationship (polymorphic one-to-many)."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        name: str,
        type: Optional[str] = None,
        id: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related)
        self.name = name
        self.type = type or f"{name}_type"
        self.id = id or f"{name}_id"
        self.local_key = parent.get_key_name()

    def add_constraints(self) -> None:
        query = self.get_query()
        query.where(self.type, self.parent.__class__.__name__)
        query.where(self.id, self.parent.get_key())

    def get_results(self) -> Collection:
        self.add_constraints()
        results = self.get_query().get()
        return Collection([self.related._hydrate(r) for r in results])


class MorphToMany(Relationship):
    """MorphToMany relationship (polymorphic many-to-many)."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        name: str,
        table: Optional[str] = None,
        foreign_key: Optional[str] = None,
        related_key: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related)
        self.name = name
        self.table = table or f"{name}s"
        self.foreign_key = foreign_key or f"{name}_id"
        self.related_key = related_key or f"{related.__name__.lower()}_id"
        self.type = f"{name}_type"
        self.local_key = parent.get_key_name()

    def get_query(self) -> QueryBuilder:
        if self._query is None:
            query = self.related.query()
            query.from_(self.table)
            query.join(
                self.related().get_table(),
                f"{self.related().get_table()}.{self.related().get_key_name()}",
                "=",
                f"{self.table}.{self.related_key}"
            )
            query.where(f"{self.table}.{self.foreign_key}", self.parent.get_key())
            query.where(f"{self.table}.{self.type}", self.parent.__class__.__name__)
            self._query = query
        return self._query

    def get_results(self) -> Collection:
        query = self.get_query()
        results = query.get()
        return Collection([self.related._hydrate(r) for r in results])


class MorphedByMany(Relationship):
    """MorphedByMany relationship (inverse polymorphic many-to-many)."""

    def __init__(
        self,
        parent: "Model",
        related: Type["Model"],
        name: str,
        table: Optional[str] = None,
        foreign_key: Optional[str] = None,
        related_key: Optional[str] = None,
    ) -> None:
        super().__init__(parent, related)
        self.name = name
        self.table = table or f"{name}s"
        self.foreign_key = foreign_key or f"{related.__name__.lower()}_id"
        self.related_key = related_key or f"{name}_id"
        self.type = f"{name}_type"
        self.local_key = parent.get_key_name()

    def get_query(self) -> QueryBuilder:
        if self._query is None:
            query = self.related.query()
            query.from_(self.table)
            query.join(
                self.related().get_table(),
                f"{self.related().get_table()}.{self.related().get_key_name()}",
                "=",
                f"{self.table}.{self.foreign_key}"
            )
            query.where(f"{self.table}.{self.related_key}", self.parent.get_key())
            query.where(f"{self.table}.{self.type}", self.related.__name__)
            self._query = query
        return self._query

    def get_results(self) -> Collection:
        query = self.get_query()
        results = query.get()
        return Collection([self.related._hydrate(r) for r in results])


# Additional relationship utilities

def has_one(
    parent: "Model",
    related: Type["Model"],
    foreign_key: Optional[str] = None,
    local_key: Optional[str] = None,
) -> HasOne:
    """Create a has-one relationship."""
    return HasOne(parent, related, foreign_key, local_key)


def has_many(
    parent: "Model",
    related: Type["Model"],
    foreign_key: Optional[str] = None,
    local_key: Optional[str] = None,
) -> HasMany:
    """Create a has-many relationship."""
    return HasMany(parent, related, foreign_key, local_key)


def belongs_to(
    parent: "Model",
    related: Type["Model"],
    foreign_key: Optional[str] = None,
    owner_key: Optional[str] = None,
) -> BelongsTo:
    """Create a belongs-to relationship."""
    return BelongsTo(parent, related, foreign_key, owner_key)


def belongs_to_many(
    parent: "Model",
    related: Type["Model"],
    table: Optional[str] = None,
    foreign_key: Optional[str] = None,
    related_key: Optional[str] = None,
) -> BelongsToMany:
    """Create a many-to-many relationship."""
    return BelongsToMany(parent, related, table, foreign_key, related_key)


def morph_one(
    parent: "Model",
    related: Type["Model"],
    name: str,
    type: Optional[str] = None,
    id: Optional[str] = None,
) -> MorphOne:
    """Create a morph-one relationship."""
    return MorphOne(parent, related, name, type, id)


def morph_many(
    parent: "Model",
    related: Type["Model"],
    name: str,
    type: Optional[str] = None,
    id: Optional[str] = None,
) -> MorphMany:
    """Create a morph-many relationship."""
    return MorphMany(parent, related, name, type, id)


def morph_to(
    parent: "Model",
    name: str,
    type: Optional[str] = None,
    id: Optional[str] = None,
) -> MorphTo:
    """Create a morph-to relationship."""
    return MorphTo(parent, name, type, id)


def morph_to_many(
    parent: "Model",
    related: Type["Model"],
    name: str,
    table: Optional[str] = None,
    foreign_key: Optional[str] = None,
    related_key: Optional[str] = None,
) -> MorphToMany:
    """Create a morph-to-many relationship."""
    return MorphToMany(parent, related, name, table, foreign_key, related_key)


def morphed_by_many(
    parent: "Model",
    related: Type["Model"],
    name: str,
    table: Optional[str] = None,
    foreign_key: Optional[str] = None,
    related_key: Optional[str] = None,
) -> MorphedByMany:
    """Create a morphed-by-many relationship."""
    return MorphedByMany(parent, related, name, table, foreign_key, related_key)