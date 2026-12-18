"""LaravelPy Eloquent ORM."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Union, Type, TypeVar, ClassVar, get_type_hints
import copy
import uuid
import ulid
from datetime import datetime
from dataclasses import dataclass, field

# Local imports
import sys
import os
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from .connection import Connection
from .query import QueryBuilder, Expression
from .relations import (
    HasOne,
    HasMany,
    BelongsTo,
    BelongsToMany,
    MorphTo,
    MorphOne,
    MorphMany,
    MorphToMany,
    MorphedByMany,
)
from .pagination import PaginationResult, SimplePaginationResult


T = TypeVar("T", bound="Model")


@dataclass
class ModelAttributes:
    """Container for model attributes and their state."""
    attributes: Dict[str, Any] = field(default_factory=dict)
    original: Dict[str, Any] = field(default_factory=dict)
    changes: Dict[str, Any] = field(default_factory=dict)
    casts: Dict[str, str] = field(default_factory=dict)
    dates: List[str] = field(default_factory=list)
    mutators: Dict[str, Callable] = field(default_factory=dict)
    accessors: Dict[str, Callable] = field(default_factory=dict)


class Model:
    """
    LaravelPy Eloquent Model.

    Base model class with ORM functionality.
    """

    # Table configuration
    table: Optional[str] = None
    primary_key: str = "id"
    key_type: str = "int"
    incrementing: bool = True
    with_: List[str] = []  # Eager load by default

    # Mass assignment
    fillable: List[str] = []
    guarded: List[str] = ["*"]

    # Attribute casting
    casts: Dict[str, str] = {}

    # Dates
    dates: List[str] = []
    date_format: Optional[str] = None

    # Hidden/visible
    hidden: List[str] = []
    visible: List[str] = []

    # Appends
    appends: List[str] = []

    # Events
    dispatch_events: bool = True

    # Connection
    _connection: Optional[Connection] = None
    _connection_resolver: Optional[Callable] = None

    # Internal state
    _attributes: ModelAttributes = field(default_factory=ModelAttributes)
    _relations: Dict[str, Any] = field(default_factory=dict)
    _loads: List[str] = field(default_factory=list)  # Eager loads
    _appends: Dict[str, Any] = field(default_factory=dict)
    _exists: bool = False
    _was_recently_created: bool = False
    _snake_attributes: bool = True

    # Observer
    _observers: List[Any] = []

    def __init__(self, attributes: Optional[Dict[str, Any]] = None, exists: bool = False) -> None:
        """Initialize a new model instance."""
        self._attributes = ModelAttributes()
        self._relations = {}
        self._loads = []
        self._appends = {}
        self._exists = exists
        self._was_recently_created = False

        # Set default attribute values from casts first
        self._initialize_casts()

        if attributes:
            self.fill(attributes)

        self._initialize_accessors_mutators()

    def _initialize_casts(self) -> None:
        """Initialize default attribute values from casts."""
        for key, cast_type in self.casts.items():
            if cast_type == "array" or cast_type == "json":
                self._attributes.attributes[key] = []
            elif cast_type == "boolean":
                self._attributes.attributes[key] = False
            elif cast_type == "integer":
                self._attributes.attributes[key] = 0
            elif cast_type == "float":
                self._attributes.attributes[key] = 0.0
            elif cast_type == "date" or cast_type == "datetime":
                self._attributes.attributes[key] = None

    def _initialize_accessors_mutators(self) -> None:
        """Find accessor and mutator methods."""
        for name in dir(self):
            if name.startswith("get_") and name.endswith("_attribute"):
                attr_name = name[4:-10]  # Remove get_ and _attribute
                # Get the unbound function from the class
                unbound = getattr(self.__class__, name)
                self._attributes.accessors[attr_name] = unbound
            elif name.startswith("set_") and name.endswith("_attribute"):
                attr_name = name[4:-10]
                unbound = getattr(self.__class__, name)
                self._attributes.mutators[attr_name] = unbound

    # =========================================================================
    # Connection
    # =========================================================================

    @classmethod
    def set_connection_resolver(cls, resolver: Callable) -> None:
        """Set the connection resolver."""
        cls._connection_resolver = resolver

    @classmethod
    def resolve_connection(cls, connection: Optional[str] = None) -> Connection:
        """Resolve a database connection."""
        if cls._connection_resolver:
            return cls._connection_resolver(connection)
        raise RuntimeError("No connection resolver set. Call Model.set_connection_resolver() first.")

    @classmethod
    def get_connection(cls) -> Connection:
        """Get the model's database connection."""
        if cls._connection is None:
            cls._connection = cls.resolve_connection()
        return cls._connection

    @classmethod
    def set_connection(cls, connection: Connection) -> None:
        """Set the model's database connection."""
        cls._connection = connection

    def get_connection(self) -> Connection:
        """Get the model's database connection."""
        return self.__class__.get_connection()

    def set_connection(self, connection: Connection) -> "Model":
        """Set the model's database connection."""
        self._connection = connection
        return self

    def get_table(self) -> str:
        """Get the table name."""
        if self.table:
            return self.table
        # Generate from class name
        name = self.__class__.__name__
        import re
        table = re.sub('([A-Z]+)', r'_\1', name).lower().strip('_') + "s"
        return table

    def get_key_name(self) -> str:
        """Get the primary key name."""
        return self.primary_key

    def get_key_type(self) -> str:
        """Get the primary key type."""
        return self.key_type

    def get_incrementing(self) -> bool:
        """Check if IDs are incrementing."""
        return self.incrementing

    # =========================================================================
    # Query Builder
    # =========================================================================

    @classmethod
    def query(cls) -> QueryBuilder:
        """Get a new query builder for the model."""
        connection = cls.get_connection()
        query = connection.table(cls().get_table())
        query._model = cls
        return query

    @classmethod
    def new_query(cls) -> QueryBuilder:
        """Get a new query builder (alias for query)."""
        return cls.query()

    def new_query(self) -> QueryBuilder:
        """Get a new query builder for the model instance."""
        return self.__class__.query()

    # =========================================================================
    # Basic CRUD
    # =========================================================================

    @classmethod
    def all(cls, columns: List[str] = ["*"]) -> List["Model"]:
        """Get all models."""
        return cls.query().get(columns).map(cls._hydrate).all()

    @classmethod
    def find(cls, id: Any, columns: List[str] = ["*"]) -> Optional["Model"]:
        """Find a model by primary key."""
        result = cls.query().where(cls().get_key_name(), id).first(columns)
        if result:
            return cls._hydrate(result)
        return None

    @classmethod
    def find_or_fail(cls, id: Any, columns: List[str] = ["*"]) -> "Model":
        """Find a model by primary key or raise exception."""
        result = cls.find(id, columns)
        if result is None:
            from laravelpy_core.exceptions import NotFoundHttpException
            raise NotFoundHttpException(f"No query results for model [{cls.__name__}].")
        return result

    @classmethod
    def first(cls, columns: List[str] = ["*"]) -> Optional["Model"]:
        """Get the first model."""
        result = cls.query().first(columns)
        if result:
            return cls._hydrate(result)
        return None

    @classmethod
    def first_or_fail(cls, columns: List[str] = ["*"]) -> "Model":
        """Get the first model or raise exception."""
        result = cls.first(columns)
        if result is None:
            from laravelpy_core.exceptions import NotFoundHttpException
            raise NotFoundHttpException(f"No query results for model [{cls.__name__}].")
        return result

    @classmethod
    def find_many(cls, ids: List[Any], columns: List[str] = ["*"]) -> List["Model"]:
        """Find multiple models by primary key."""
        results = cls.query().where_in(cls().get_key_name(), ids).get(columns)
        return [cls._hydrate(r) for r in results]

    # =========================================================================
    # Create / Save / Update / Delete
    # =========================================================================

    @classmethod
    def create(cls, attributes: Dict[str, Any]) -> "Model":
        """Create a new model instance."""
        model = cls(attributes)
        model.save()
        return model

    @classmethod
    def create_many(cls, records: List[Dict[str, Any]]) -> List["Model"]:
        """Create multiple model instances."""
        return [cls.create(record) for record in records]

    @classmethod
    def force_create(cls, attributes: Dict[str, Any]) -> "Model":
        """Create a new model instance (bypass mass assignment)."""
        model = cls()
        model.force_fill(attributes)
        model.save()
        return model

    def save(self, options: Dict[str, Any] = None) -> bool:
        """Save the model to the database."""
        if self._exists:
            return self._perform_update()
        return self._perform_insert()

    def _perform_insert(self) -> bool:
        """Perform model insert."""
        if self.dispatch_events:
            self.fire_model_event("creating")

        attributes = self.get_attributes_for_insert()

        # Set created_at/updated_at
        if self._has_timestamp("created_at"):
            attributes["created_at"] = self._get_fresh_timestamp()
        if self._has_timestamp("updated_at"):
            attributes["updated_at"] = self._get_fresh_timestamp()

        query = self.new_query()
        self._insert_and_set_id(query, attributes)

        self._exists = True
        self._was_recently_created = True
        self._attributes.original = copy.deepcopy(self._attributes.attributes)
        self._attributes.changes = {}

        if self.dispatch_events:
            self.fire_model_event("created")

        return True

    def _perform_update(self) -> bool:
        """Perform model update."""
        if self.dispatch_events:
            self.fire_model_event("updating")

        dirty = self.get_dirty()
        if not dirty:
            return True

        # Set updated_at
        if self._has_timestamp("updated_at"):
            dirty["updated_at"] = self._get_fresh_timestamp()

        query = self.new_query()
        query.where(self.get_key_name(), self.get_key())
        query.update(dirty)

        self._attributes.original = copy.deepcopy(self._attributes.attributes)
        self._attributes.changes = {}

        if self.dispatch_events:
            self.fire_model_event("updated")

        return True

    def _insert_and_set_id(self, query: QueryBuilder, attributes: Dict[str, Any]) -> None:
        """Insert and set the ID."""
        if self.incrementing and self.key_type == "int":
            id_ = query.insert_get_id(attributes)
            self._attributes.attributes[self.get_key_name()] = id_
        elif self.incrementing and self.key_type == "string":
            # UUID/ULID
            import uuid as uuid_module
            id_ = str(uuid_module.uuid4())
            attributes[self.get_key_name()] = id_
            query.insert([attributes])
            self._attributes.attributes[self.get_key_name()] = id_
        else:
            query.insert([attributes])

    def delete(self) -> bool:
        """Delete the model from the database."""
        if not self._exists:
            return False

        if self.dispatch_events:
            self.fire_model_event("deleting")

        query = self.new_query()
        query.where(self.get_key_name(), self.get_key())
        query.delete()

        self._exists = False

        if self.dispatch_events:
            self.fire_model_event("deleted")

        return True

    @classmethod
    def destroy(cls, ids: Union[List[Any], Any]) -> int:
        """Delete models by primary key."""
        if not isinstance(ids, list):
            ids = [ids]

        query = cls.query()
        query.where_in(cls().get_key_name(), ids)
        return query.delete()

    def restore(self) -> bool:
        """Restore a soft-deleted model."""
        # Implementation would require soft delete trait
        return False

    def force_delete(self) -> bool:
        """Force delete a soft-deleted model."""
        return self.delete()

    # =========================================================================
    # Mass Assignment
    # =========================================================================

    def fill(self, attributes: Dict[str, Any]) -> "Model":
        """Fill the model with attributes (respects fillable/guarded)."""
        for key, value in attributes.items():
            if self._is_fillable(key):
                self.set_attribute(key, value)
        return self

    def force_fill(self, attributes: Dict[str, Any]) -> "Model":
        """Fill the model with attributes (bypasses fillable/guarded)."""
        for key, value in attributes.items():
            self.set_attribute(key, value)
        return self

    def _is_fillable(self, key: str) -> bool:
        """Check if attribute is fillable."""
        if key in self.guarded:
            return False
        if self.fillable:
            return key in self.fillable
        return True  # If no fillable defined, all non-guarded are fillable

    # =========================================================================
    # Attribute Access
    # =========================================================================

    def get_attribute(self, key: str) -> Any:
        """Get an attribute value."""
        # Check relations first
        if key in self._relations:
            return self._relations[key]

        # Check accessors
        if key in self._attributes.accessors:
            return self._attributes.accessors[key](self)

        # Get from attributes
        value = self._attributes.attributes.get(key)

        # Apply casts
        if key in self.casts:
            value = self._cast_attribute(key, value)

        # Apply date mutators
        if key in self.dates or key in self._attributes.dates:
            value = self._serialize_date(value)

        return value

    def set_attribute(self, key: str, value: Any) -> "Model":
        """Set an attribute value."""
        # Apply mutators
        if key in self._attributes.mutators:
            value = self._attributes.mutators[key](self, value)

        # Apply casts for setting
        if key in self.casts:
            value = self._cast_attribute_for_set(key, value)

        # Track changes
        if key in self._attributes.original and self._attributes.original[key] != value:
            self._attributes.changes[key] = value
        elif key not in self._attributes.original:
            self._attributes.changes[key] = value

        self._attributes.attributes[key] = value
        return self

    def get_attributes(self) -> Dict[str, Any]:
        """Get all attributes."""
        return dict(self._attributes.attributes)

    def get_original(self, key: Optional[str] = None) -> Any:
        """Get original attribute value(s)."""
        if key:
            return self._attributes.original.get(key)
        return dict(self._attributes.original)

    def get_changes(self) -> Dict[str, Any]:
        """Get changed attributes."""
        return dict(self._attributes.changes)

    def get_dirty(self) -> Dict[str, Any]:
        """Get dirty (changed) attributes."""
        return dict(self._attributes.changes)

    def is_dirty(self, attributes: Optional[List[str]] = None) -> bool:
        """Check if model or specific attributes are dirty."""
        if attributes:
            return any(attr in self._attributes.changes for attr in attributes)
        return bool(self._attributes.changes)

    def is_clean(self, attributes: Optional[List[str]] = None) -> bool:
        """Check if model or specific attributes are clean."""
        return not self.is_dirty(attributes)

    def was_changed(self, attributes: Optional[List[str]] = None) -> bool:
        """Check if model or specific attributes were changed."""
        return self.is_dirty(attributes)

    def sync_original(self) -> "Model":
        """Sync original attributes with current."""
        self._attributes.original = copy.deepcopy(self._attributes.attributes)
        self._attributes.changes = {}
        return self

    def sync_original_attributes(self, attributes: List[str]) -> "Model":
        """Sync specific original attributes."""
        for attr in attributes:
            if attr in self._attributes.attributes:
                self._attributes.original[attr] = self._attributes.attributes[attr]
                if attr in self._attributes.changes:
                    del self._attributes.changes[attr]
        return self

    # =========================================================================
    # Attribute Casting
    # =========================================================================

    def _cast_attribute(self, key: str, value: Any) -> Any:
        """Cast an attribute for getting."""
        cast_type = self.casts.get(key)

        if value is None:
            return None

        if cast_type == "int" or cast_type == "integer":
            return int(value)
        elif cast_type == "float" or cast_type == "double":
            return float(value)
        elif cast_type == "bool" or cast_type == "boolean":
            return bool(value)
        elif cast_type == "string":
            return str(value)
        elif cast_type == "array" or cast_type == "json":
            import json
            if isinstance(value, str):
                try:
                    return json.loads(value)
                except Exception:
                    return []
            return value
        elif cast_type == "object":
            import json
            if isinstance(value, str):
                try:
                    return json.loads(value)
                except Exception:
                    return {}
            return value
        elif cast_type == "date":
            return self._as_date(value)
        elif cast_type == "datetime":
            return self._as_datetime(value)
        elif cast_type == "timestamp":
            return self._as_timestamp(value)
        elif cast_type == "decimal":
            from decimal import Decimal
            return Decimal(str(value))
        elif cast_type == "uuid":
            import uuid
            return uuid.UUID(str(value))

        return value

    def _cast_attribute_for_set(self, key: str, value: Any) -> Any:
        """Cast an attribute for setting."""
        cast_type = self.casts.get(key)

        if cast_type in ("array", "json", "object"):
            import json
            return json.dumps(value)
        elif cast_type in ("date", "datetime", "timestamp"):
            if isinstance(value, datetime):
                return value
            # Could parse string dates here
            return value

        return value

    def _as_date(self, value: Any) -> Optional[datetime]:
        """Convert value to date."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace('Z', '+00:00'))
            except Exception:
                return None
        return None

    def _as_datetime(self, value: Any) -> Optional[datetime]:
        """Convert value to datetime."""
        return self._as_date(value)

    def _as_timestamp(self, value: Any) -> Optional[int]:
        """Convert value to timestamp."""
        dt = self._as_datetime(value)
        if dt:
            return int(dt.timestamp())
        return None

    def _serialize_date(self, value: Any) -> Any:
        """Serialize a date for JSON."""
        if value is None:
            return None
        if isinstance(value, datetime):
            if self.date_format:
                return value.strftime(self.date_format)
            return value.isoformat()
        return value

    def _has_timestamp(self, column: str) -> bool:
        """Check if model has a timestamp column."""
        return column in self._attributes.attributes

    def _get_fresh_timestamp(self) -> datetime:
        """Get a fresh timestamp."""
        return datetime.now()

    # =========================================================================
    # Model Key
    # =========================================================================

    def get_key(self) -> Any:
        """Get the primary key value."""
        return self.get_attribute(self.get_key_name())

    def set_key(self, key: Any) -> "Model":
        """Set the primary key value."""
        return self.set_attribute(self.get_key_name(), key)

    def get_key_name(self) -> str:
        """Get the primary key name."""
        return self.primary_key

    def get_qualified_key_name(self) -> str:
        """Get fully qualified key name."""
        return f"{self.get_table()}.{self.get_key_name()}"

    # =========================================================================
    # Existence
    # =========================================================================

    def exists(self) -> bool:
        """Check if model exists in database."""
        return self._exists

    def doesnt_exist(self) -> bool:
        """Check if model doesn't exist in database."""
        return not self._exists

    # =========================================================================
    # Relationships
    # =========================================================================

    def has_one(self, related: Type["Model"], foreign_key: Optional[str] = None, local_key: Optional[str] = None) -> HasOne:
        """Define a has-one relationship."""
        return HasOne(self, related, foreign_key, local_key)

    def has_many(self, related: Type["Model"], foreign_key: Optional[str] = None, local_key: Optional[str] = None) -> HasMany:
        """Define a has-many relationship."""
        return HasMany(self, related, foreign_key, local_key)

    def belongs_to(self, related: Type["Model"], foreign_key: Optional[str] = None, owner_key: Optional[str] = None) -> BelongsTo:
        """Define a belongs-to relationship."""
        return BelongsTo(self, related, foreign_key, owner_key)

    def belongs_to_many(
        self,
        related: Type["Model"],
        table: Optional[str] = None,
        foreign_key: Optional[str] = None,
        related_key: Optional[str] = None,
    ) -> BelongsToMany:
        """Define a many-to-many relationship."""
        return BelongsToMany(self, related, table, foreign_key, related_key)

    def morph_one(self, related: Type["Model"], name: str, type: Optional[str] = None, id: Optional[str] = None) -> MorphOne:
        """Define a polymorphic one-to-one relationship."""
        return MorphOne(self, related, name, type, id)

    def morph_many(self, related: Type["Model"], name: str, type: Optional[str] = None, id: Optional[str] = None) -> MorphMany:
        """Define a polymorphic one-to-many relationship."""
        return MorphMany(self, related, name, type, id)

    def morph_to(self, name: str, type: Optional[str] = None, id: Optional[str] = None) -> MorphTo:
        """Define a polymorphic many-to-one relationship."""
        return MorphTo(self, name, type, id)

    def morph_to_many(
        self,
        related: Type["Model"],
        name: str,
        table: Optional[str] = None,
        foreign_key: Optional[str] = None,
        related_key: Optional[str] = None,
    ) -> MorphToMany:
        """Define a polymorphic many-to-many relationship."""
        return MorphToMany(self, related, name, table, foreign_key, related_key)

    def morphed_by_many(
        self,
        related: Type["Model"],
        name: str,
        table: Optional[str] = None,
        foreign_key: Optional[str] = None,
        related_key: Optional[str] = None,
    ) -> MorphedByMany:
        """Define an inverse polymorphic many-to-many relationship."""
        return MorphedByMany(self, related, name, table, foreign_key, related_key)

    # =========================================================================
    # Eager Loading
    # =========================================================================

    def load(self, *relations: str) -> "Model":
        """Eager load relationships."""
        for relation in relations:
            if "." in relation:
                # Nested eager loading
                parts = relation.split(".")
                parent = self.load(parts[0])
                if parent and parts[0] in parent._relations:
                    getattr(parent._relations[parts[0]], "load")(".".join(parts[1:]))
            else:
                self._load_relationship(relation)
        return self

    def _load_relationship(self, name: str) -> None:
        """Load a single relationship."""
        if name in self._relations:
            return  # Already loaded

        # Get the relationship method
        method = getattr(self, name, None)
        if method and callable(method):
            relation = method()
            if hasattr(relation, "get_results"):
                self._relations[name] = relation.get_results()
            else:
                self._relations[name] = relation

    def load_missing(self, *relations: str) -> "Model":
        """Load relationships if not already loaded."""
        for relation in relations:
            if relation not in self._relations:
                self.load(relation)
        return self

    # =========================================================================
    # Scopes
    # =========================================================================

    @classmethod
    def scope(cls, name: str, callback: Callable[[QueryBuilder], QueryBuilder]) -> "Model":
        """Define a global scope."""
        # Global scopes would be applied to all queries
        if not hasattr(cls, "_global_scopes"):
            cls._global_scopes = {}
        cls._global_scopes[name] = callback
        return cls

    def local_scope(self, name: str, callback: Callable[[QueryBuilder], QueryBuilder]) -> "Model":
        """Apply a local scope to the current query."""
        query = self.new_query()
        callback(query)
        return self

    def without_global_scopes(self, *scopes: str) -> QueryBuilder:
        """Get query builder without global scopes."""
        query = self.new_query()
        # Remove specified scopes
        return query

    def without_global_scope(self, scope: str) -> QueryBuilder:
        """Get query builder without a specific global scope."""
        return self.without_global_scopes(scope)

    # =========================================================================
    # Events
    # =========================================================================

    def fire_model_event(self, event: str) -> bool:
        """Fire a model event."""
        if not self.dispatch_events:
            return True

        # Fire observers
        for observer in self._observers:
            method = getattr(observer, event, None)
            if method and callable(method):
                result = method(self)
                if result is False:
                    return False

        # Fire static events
        method = getattr(self.__class__, event, None)
        if method and callable(method):
            result = method(self)
            if result is False:
                return False

        return True

    # =========================================================================
    # Serialization
    # =========================================================================

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        attributes = self.get_attributes()

        # Add relations
        for key, value in self._relations.items():
            if hasattr(value, "to_dict"):
                attributes[key] = value.to_dict()
            elif isinstance(value, list):
                attributes[key] = [v.to_dict() if hasattr(v, "to_dict") else v for v in value]
            else:
                attributes[key] = value

        # Add appends
        for append in self.appends:
            if hasattr(self, append):
                attr = getattr(self, append)
                if callable(attr):
                    attributes[append] = attr()
                else:
                    attributes[append] = attr

        # Filter hidden
        for hidden in self.hidden:
            attributes.pop(hidden, None)

        # Filter visible
        if self.visible:
            attributes = {k: v for k, v in attributes.items() if k in self.visible}

        return attributes

    def to_json(self, **kwargs: Any) -> str:
        """Convert model to JSON."""
        import json
        return json.dumps(self.to_dict(), **kwargs)

    def to_array(self) -> Dict[str, Any]:
        """Alias for to_dict."""
        return self.to_dict()

    def __iter__(self):
        """Make model iterable."""
        return iter(self.to_dict().items())

    # =========================================================================
    # Pagination
    # =========================================================================

    @classmethod
    def paginate(cls, per_page: int = 15, page: Optional[int] = None, page_name: str = "page") -> PaginationResult:
        """Paginate model query."""
        query = cls.query()
        result = query.paginate(per_page, page, page_name)
        result.items = [cls._hydrate(item) for item in result.items]
        return result

    @classmethod
    def simple_paginate(cls, per_page: int = 15, page: Optional[int] = None, page_name: str = "page") -> SimplePaginationResult:
        """Simple pagination."""
        query = cls.query()
        result = query.simple_paginate(per_page, page, page_name)
        result.items = [cls._hydrate(item) for item in result.items]
        return result

    # =========================================================================
    # Utility
    # =========================================================================

    @classmethod
    def _hydrate(cls, data: Dict[str, Any]) -> "Model":
        """Create a model instance from raw data."""
        model = cls(data, exists=True)
        model._attributes.original = copy.deepcopy(data)
        model._exists = True
        return model

    def fresh(self, columns: List[str] = ["*"]) -> Optional["Model"]:
        """Get a fresh instance of the model from the database."""
        return self.__class__.find(self.get_key(), columns)

    def refresh(self) -> "Model":
        """Refresh the model from the database."""
        if not self._exists:
            return self

        fresh = self.fresh()
        if fresh:
            self._attributes.attributes = fresh._attributes.attributes
            self._attributes.original = fresh._attributes.original
            self._attributes.changes = {}
            self._relations = fresh._relations
        return self

    def replicate(self, except_: List[str] = None) -> "Model":
        """Replicate the model."""
        except_ = except_ or []
        attributes = {k: v for k, v in self.get_attributes().items() if k not in except_}
        return self.__class__(attributes)

    def __repr__(self) -> str:
        key = self.get_key()
        return f"<{self.__class__.__name__} {self.get_key_name()}: {key}>"

    def __getattr__(self, name: str) -> Any:
        """Magic attribute access."""
        if name in self._attributes.attributes or name in self.casts or name in self._attributes.accessors:
            return self.get_attribute(name)
        if name in self._relations:
            return self._relations[name]
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def __setattr__(self, name: str, value: Any) -> None:
        """Magic attribute setting."""
        # Allow normal attribute setting for internal attributes
        if name.startswith("_") or name in ("table", "primary_key", "key_type", "incrementing", "fillable", "guarded", "casts", "dates", "hidden", "visible", "appends", "dispatch_events", "with_"):
            object.__setattr__(self, name, value)
        else:
            self.set_attribute(name, value)

    def __getitem__(self, key: str) -> Any:
        return self.get_attribute(key)

    def __setitem__(self, key: str, value: Any) -> None:
        self.set_attribute(key, value)

    def __contains__(self, key: str) -> bool:
        return key in self._attributes.attributes or key in self._relations


class Collection(list):
    """
    LaravelPy Collection.

    Enhanced list for working with model collections.
    """

    def __init__(self, items: List[Any] = None) -> None:
        super().__init__(items or [])

    def map(self, callback: Callable) -> "Collection":
        """Map over items."""
        return Collection([callback(item) for item in self])

    def filter(self, callback: Callable) -> "Collection":
        """Filter items."""
        return Collection([item for item in self if callback(item)])

    def reject(self, callback: Callable) -> "Collection":
        """Reject items."""
        return Collection([item for item in self if not callback(item)])

    def each(self, callback: Callable) -> "Collection":
        """Iterate over items."""
        for item in self:
            callback(item)
        return self

    def first(self) -> Any:
        """Get first item."""
        return self[0] if self else None

    def last(self) -> Any:
        """Get last item."""
        return self[-1] if self else None

    def contains(self, key: Any, operator: Any = None, value: Any = None) -> bool:
        """Check if collection contains item."""
        if operator is None and value is None:
            return key in self
        # More complex logic for key/operator/value
        return False

    def pluck(self, key: str) -> "Collection":
        """Pluck a key from each item."""
        result = []
        for item in self:
            if hasattr(item, key):
                result.append(getattr(item, key))
            elif isinstance(item, dict) and key in item:
                result.append(item[key])
        return Collection(result)

    def to_dict(self) -> List[Dict[str, Any]]:
        """Convert all items to dict."""
        return [item.to_dict() if hasattr(item, "to_dict") else item for item in self]

    def to_json(self, **kwargs: Any) -> str:
        """Convert to JSON."""
        import json
        return json.dumps(self.to_dict(), **kwargs)

    def group_by(self, key: str) -> "Collection":
        """Group items by key."""
        from collections import defaultdict
        grouped = defaultdict(list)
        for item in self:
            if hasattr(item, key):
                grouped[getattr(item, key)].append(item)
            elif isinstance(item, dict) and key in item:
                grouped[item[key]].append(item)
        # Return a dict-like Collection that supports string key access
        result = Collection()
        result._grouped_data = dict(grouped)
        return result

    def key_by(self, key: str) -> "Collection":
        """Key items by key."""
        result = {}
        for item in self:
            if hasattr(item, key):
                result[getattr(item, key)] = item
            elif isinstance(item, dict) and key in item:
                result[item[key]] = item
        keyed_collection = Collection()
        keyed_collection._keyed_data = result
        return keyed_collection

    def unique(self, key: Optional[str] = None) -> "Collection":
        """Get unique items."""
        seen = set()
        result = []
        for item in self:
            if key:
                val = getattr(item, key) if hasattr(item, key) else item.get(key) if isinstance(item, dict) else None
            else:
                val = item
            if val not in seen:
                seen.add(val)
                result.append(item)
        return Collection(result)

    def __getitem__(self, key):
        """Support dict-like access for group_by and key_by results."""
        if hasattr(self, '_grouped_data') and key in self._grouped_data:
            return self._grouped_data[key]
        if hasattr(self, '_keyed_data') and key in self._keyed_data:
            return self._keyed_data[key]
        return super().__getitem__(key)

    def __contains__(self, key):
        """Support 'in' operator for group_by and key_by results."""
        if hasattr(self, '_grouped_data') and key in self._grouped_data:
            return True
        if hasattr(self, '_keyed_data') and key in self._keyed_data:
            return True
        return super().__contains__(key)