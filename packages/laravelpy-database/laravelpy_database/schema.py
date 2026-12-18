"""LaravelPy Schema Builder and Blueprint."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Union
from enum import Enum

# Local imports
import sys
import os
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from .connection import Connection
from .grammar import Grammar, MySqlGrammar, PostgresGrammar, SQLiteGrammar


class ColumnType(Enum):
    """Supported column types."""
    INCREMENTS = "increments"
    BIG_INCREMENTS = "bigIncrements"
    INTEGER = "integer"
    BIG_INTEGER = "bigInteger"
    SMALL_INTEGER = "smallInteger"
    TINY_INTEGER = "tinyInteger"
    MEDIUM_INTEGER = "mediumInteger"
    UNSIGNED_INTEGER = "unsignedInteger"
    UNSIGNED_BIG_INTEGER = "unsignedBigInteger"
    STRING = "string"
    TEXT = "text"
    MEDIUM_TEXT = "mediumText"
    LONG_TEXT = "longText"
    BINARY = "binary"
    BOOLEAN = "boolean"
    DATE = "date"
    DATE_TIME = "dateTime"
    DATE_TIME_TZ = "dateTimeTz"
    TIME = "time"
    TIME_TZ = "timeTz"
    TIMESTAMP = "timestamp"
    TIMESTAMP_TZ = "timestampTz"
    YEAR = "year"
    DECIMAL = "decimal"
    FLOAT = "float"
    DOUBLE = "double"
    UUID = "uuid"
    ULID = "ulid"
    JSON = "json"
    JSONB = "jsonb"
    ENUM = "enum"
    SET = "set"
    GEOMETRY = "geometry"
    POINT = "point"
    POLYGON = "polygon"
    LINESTRING = "linestring"
    MULTI_POINT = "multiPoint"
    MULTI_POLYGON = "multiPolygon"
    MULTI_LINESTRING = "multiLineString"
    GEOMETRY_COLLECTION = "geometryCollection"
    IP_ADDRESS = "ipAddress"
    MAC_ADDRESS = "macAddress"
    UUID_MORPH = "uuidMorph"
    ULID_MORPH = "ulidMorph"
    ID = "id"
    BIG_ID = "bigId"
    FOREIGN_ID = "foreignId"
    FOREIGN_ULID = "foreignUlid"
    MORPHS = "morphs"
    SOFT_DELETES = "softDeletes"
    TIMESTAMPS = "timestamps"
    TIMESTAMPS_TZ = "timestampsTz"
    REMEMBER_TOKEN = "rememberToken"


class Column:
    """Blueprint column definition."""

    def __init__(
        self,
        name: str,
        type: ColumnType,
        length: Optional[int] = None,
        precision: Optional[int] = None,
        scale: Optional[int] = None,
    ) -> None:
        self.name = name
        self.type = type
        self.length = length
        self.precision = precision
        self.scale = scale
        self._attributes: Dict[str, Any] = {
            "nullable": False,
            "default": None,
            "auto_increment": False,
            "unsigned": False,
            "comment": None,
            "collation": None,
            "charset": None,
            "use_current": False,
            "precision": precision,
            "scale": scale,
        }
        self._index: Optional[str] = None
        self._foreign: Optional[Dict[str, Any]] = None

    # =========================================================================
    # Modifiers
    # =========================================================================

    def nullable(self, value: bool = True) -> "Column":
        self._attributes["nullable"] = value
        return self

    def not_nullable(self) -> "Column":
        self._attributes["nullable"] = False
        return self

    def default(self, value: Any) -> "Column":
        self._attributes["default"] = value
        return self

    def unsigned(self) -> "Column":
        self._attributes["unsigned"] = True
        return self

    def auto_increment(self) -> "Column":
        self._attributes["auto_increment"] = True
        return self

    def comment(self, comment: str) -> "Column":
        self._attributes["comment"] = comment
        return self

    def collation(self, collation: str) -> "Column":
        self._attributes["collation"] = collation
        return self

    def charset(self, charset: str) -> "Column":
        self._attributes["charset"] = charset
        return self

    def use_current(self) -> "Column":
        self._attributes["use_current"] = True
        return self

    def stored_as(self, expression: str) -> "Column":
        self._attributes["stored_as"] = expression
        return self

    def virtual_as(self, expression: str) -> "Column":
        self._attributes["virtual_as"] = expression
        return self

    # =========================================================================
    # Indexes
    # =========================================================================

    def primary(self) -> "Column":
        self._index = "primary"
        return self

    def unique(self) -> "Column":
        self._index = "unique"
        return self

    def index(self, name: Optional[str] = None) -> "Column":
        self._index = "index"
        self._attributes["index_name"] = name
        return self

    def spatial_index(self) -> "Column":
        self._index = "spatial"
        return self

    # =========================================================================
    # Foreign Keys
    # =========================================================================

    def references(self, column: str) -> "Column":
        self._foreign = {"column": column}
        return self

    def on(self, table: str) -> "Column":
        if self._foreign:
            self._foreign["table"] = table
        return self

    def on_delete(self, action: str) -> "Column":
        if self._foreign:
            self._foreign["on_delete"] = action
        return self

    def on_update(self, action: str) -> "Column":
        if self._foreign:
            self._foreign["on_update"] = action
        return self

    def cascade_deletes(self) -> "Column":
        return self.on_delete("CASCADE")

    def restrict_deletes(self) -> "Column":
        return self.on_delete("RESTRICT")

    def null_on_delete(self) -> "Column":
        return self.on_delete("SET NULL")


class Blueprint:
    """
    LaravelPy Blueprint.

    Defines the structure of a database table.
    """

    def __init__(
        self,
        table: str,
        connection: Connection,
        temporary: bool = False,
        prefix: str = "",
    ) -> None:
        self.table = table
        self.connection = connection
        self.temporary = temporary
        self.prefix = prefix
        self.columns: List[Column] = []
        self.commands: List[Dict[str, Any]] = []
        self._grammar: Optional[Grammar] = None

    @property
    def grammar(self) -> Grammar:
        if self._grammar is None:
            driver = self.connection.get_config("driver", "mysql")
            if driver == "mysql":
                self._grammar = MySqlGrammar()
            elif driver in ("pgsql", "postgres"):
                self._grammar = PostgresGrammar()
            elif driver == "sqlite":
                self._grammar = SQLiteGrammar()
            else:
                self._grammar = Grammar()
        return self._grammar

    # =========================================================================
    # Column Creation Methods
    # =========================================================================

    def increments(self, name: str = "id") -> Column:
        column = Column(name, ColumnType.INCREMENTS)
        column.auto_increment().primary()
        self.columns.append(column)
        return column

    def big_increments(self, name: str = "id") -> Column:
        column = Column(name, ColumnType.BIG_INCREMENTS)
        column.auto_increment().primary()
        self.columns.append(column)
        return column

    def id(self, name: str = "id") -> Column:
        """Alias for big_increments."""
        return self.big_increments(name)

    def big_id(self, name: str = "id") -> Column:
        """Alias for big_increments."""
        return self.big_increments(name)

    def integer(self, name: str, auto_increment: bool = False) -> Column:
        column = Column(name, ColumnType.INTEGER)
        if auto_increment:
            column.auto_increment()
        self.columns.append(column)
        return column

    def big_integer(self, name: str) -> Column:
        column = Column(name, ColumnType.BIG_INTEGER)
        self.columns.append(column)
        return column

    def small_integer(self, name: str) -> Column:
        column = Column(name, ColumnType.SMALL_INTEGER)
        self.columns.append(column)
        return column

    def tiny_integer(self, name: str) -> Column:
        column = Column(name, ColumnType.TINY_INTEGER)
        self.columns.append(column)
        return column

    def medium_integer(self, name: str) -> Column:
        column = Column(name, ColumnType.MEDIUM_INTEGER)
        self.columns.append(column)
        return column

    def unsigned_integer(self, name: str) -> Column:
        column = Column(name, ColumnType.UNSIGNED_INTEGER)
        column.unsigned()
        self.columns.append(column)
        return column

    def unsigned_big_integer(self, name: str) -> Column:
        column = Column(name, ColumnType.UNSIGNED_BIG_INTEGER)
        column.unsigned()
        self.columns.append(column)
        return column

    def foreign_id(self, name: str) -> Column:
        column = Column(name, ColumnType.FOREIGN_ID)
        column.unsigned()
        self.columns.append(column)
        return column

    def foreign_id_for(self, model: type, column: Optional[str] = None) -> Column:
        """Create a foreign id column for a model."""
        if column is None:
            column = model.__name__.lower() + "_id"
        return self.foreign_id(column)

    def foreign_ulid(self, name: str) -> Column:
        column = Column(name, ColumnType.FOREIGN_ULID)
        self.columns.append(column)
        return column

    def string(self, name: str, length: int = 255) -> Column:
        column = Column(name, ColumnType.STRING, length=length)
        self.columns.append(column)
        return column

    def text(self, name: str) -> Column:
        column = Column(name, ColumnType.TEXT)
        self.columns.append(column)
        return column

    def medium_text(self, name: str) -> Column:
        column = Column(name, ColumnType.MEDIUM_TEXT)
        self.columns.append(column)
        return column

    def long_text(self, name: str) -> Column:
        column = Column(name, ColumnType.LONG_TEXT)
        self.columns.append(column)
        return column

    def binary(self, name: str) -> Column:
        column = Column(name, ColumnType.BINARY)
        self.columns.append(column)
        return column

    def boolean(self, name: str) -> Column:
        column = Column(name, ColumnType.BOOLEAN)
        self.columns.append(column)
        return column

    def date(self, name: str) -> Column:
        column = Column(name, ColumnType.DATE)
        self.columns.append(column)
        return column

    def date_time(self, name: str, precision: int = 0) -> Column:
        column = Column(name, ColumnType.DATE_TIME, precision=precision)
        self.columns.append(column)
        return column

    def date_time_tz(self, name: str, precision: int = 0) -> Column:
        column = Column(name, ColumnType.DATE_TIME_TZ, precision=precision)
        self.columns.append(column)
        return column

    def time(self, name: str, precision: int = 0) -> Column:
        column = Column(name, ColumnType.TIME, precision=precision)
        self.columns.append(column)
        return column

    def time_tz(self, name: str, precision: int = 0) -> Column:
        column = Column(name, ColumnType.TIME_TZ, precision=precision)
        self.columns.append(column)
        return column

    def timestamp(self, name: str, precision: int = 0) -> Column:
        column = Column(name, ColumnType.TIMESTAMP, precision=precision)
        self.columns.append(column)
        return column

    def timestamp_tz(self, name: str, precision: int = 0) -> Column:
        column = Column(name, ColumnType.TIMESTAMP_TZ, precision=precision)
        self.columns.append(column)
        return column

    def year(self, name: str) -> Column:
        column = Column(name, ColumnType.YEAR)
        self.columns.append(column)
        return column

    def decimal(self, name: str, precision: int = 8, scale: int = 2) -> Column:
        column = Column(name, ColumnType.DECIMAL, precision=precision, scale=scale)
        self.columns.append(column)
        return column

    def float(self, name: str, precision: int = 10, scale: int = 2) -> Column:
        column = Column(name, ColumnType.FLOAT, precision=precision, scale=scale)
        self.columns.append(column)
        return column

    def double(self, name: str, precision: int = 15, scale: int = 8) -> Column:
        column = Column(name, ColumnType.DOUBLE, precision=precision, scale=scale)
        self.columns.append(column)
        return column

    def uuid(self, name: str) -> Column:
        column = Column(name, ColumnType.UUID)
        self.columns.append(column)
        return column

    def ulid(self, name: str) -> Column:
        column = Column(name, ColumnType.ULID)
        self.columns.append(column)
        return column

    def json(self, name: str) -> Column:
        column = Column(name, ColumnType.JSON)
        self.columns.append(column)
        return column

    def jsonb(self, name: str) -> Column:
        column = Column(name, ColumnType.JSONB)
        self.columns.append(column)
        return column

    def enum(self, name: str, values: List[str]) -> Column:
        column = Column(name, ColumnType.ENUM)
        column._attributes["values"] = values
        self.columns.append(column)
        return column

    def set(self, name: str, values: List[str]) -> Column:
        column = Column(name, ColumnType.SET)
        column._attributes["values"] = values
        self.columns.append(column)
        return column

    def geometry(self, name: str, subtype: str = "geometry", srid: int = 4326) -> Column:
        column = Column(name, ColumnType.GEOMETRY)
        column._attributes["subtype"] = subtype
        column._attributes["srid"] = srid
        self.columns.append(column)
        return column

    def point(self, name: str, srid: int = 4326) -> Column:
        return self.geometry(name, "point", srid)

    def polygon(self, name: str, srid: int = 4326) -> Column:
        return self.geometry(name, "polygon", srid)

    def linestring(self, name: str, srid: int = 4326) -> Column:
        return self.geometry(name, "linestring", srid)

    def multi_point(self, name: str, srid: int = 4326) -> Column:
        return self.geometry(name, "multipoint", srid)

    def multi_polygon(self, name: str, srid: int = 4326) -> Column:
        return self.geometry(name, "multipolygon", srid)

    def multi_linestring(self, name: str, srid: int = 4326) -> Column:
        return self.geometry(name, "multilinestring", srid)

    def geometry_collection(self, name: str, srid: int = 4326) -> Column:
        return self.geometry(name, "geometrycollection", srid)

    def ip_address(self, name: str) -> Column:
        column = Column(name, ColumnType.IP_ADDRESS)
        self.columns.append(column)
        return column

    def mac_address(self, name: str) -> Column:
        column = Column(name, ColumnType.MAC_ADDRESS)
        self.columns.append(column)
        return column

    def uuid_morph(self, name: str = "uuidable") -> Column:
        column = Column(name, ColumnType.UUID_MORPH)
        self.columns.append(column)
        return column

    def ulid_morph(self, name: str = "ulidable") -> Column:
        column = Column(name, ColumnType.ULID_MORPH)
        self.columns.append(column)
        return column

    def morphs(self, name: str) -> List[Column]:
        """Add morph columns (id and type)."""
        id_col = self.unsigned_big_integer(f"{name}_id")
        type_col = self.string(f"{name}_type")
        self.index([f"{name}_id", f"{name}_type"])
        return [id_col, type_col]

    def soft_deletes(self, column: str = "deleted_at", precision: int = 0) -> Column:
        """Add soft delete timestamp column."""
        col = self.timestamp_tz(column, precision).nullable()
        col._attributes["soft_delete"] = True
        return col

    def timestamps(self, precision: int = 0) -> List[Column]:
        """Add created_at and updated_at columns."""
        created = self.timestamp("created_at", precision).nullable().use_current()
        updated = self.timestamp("updated_at", precision).nullable().use_current()
        return [created, updated]

    def timestamps_tz(self, precision: int = 0) -> List[Column]:
        """Add created_at and updated_at columns with timezone."""
        created = self.timestamp_tz("created_at", precision).nullable().use_current()
        updated = self.timestamp_tz("updated_at", precision).nullable().use_current()
        return [created, updated]

    def remember_token(self) -> Column:
        """Add remember_token column."""
        return self.string("remember_token", 100).nullable()

    # =========================================================================
    # Index Methods
    # =========================================================================

    def primary(self, columns: Union[str, List[str]], name: Optional[str] = None) -> "Blueprint":
        if isinstance(columns, str):
            columns = [columns]
        self.commands.append({
            "type": "primary",
            "columns": columns,
            "name": name,
        })
        return self

    def unique(self, columns: Union[str, List[str]], name: Optional[str] = None) -> "Blueprint":
        if isinstance(columns, str):
            columns = [columns]
        self.commands.append({
            "type": "unique",
            "columns": columns,
            "name": name,
        })
        return self

    def index(self, columns: Union[str, List[str]], name: Optional[str] = None, algorithm: Optional[str] = None) -> "Blueprint":
        if isinstance(columns, str):
            columns = [columns]
        self.commands.append({
            "type": "index",
            "columns": columns,
            "name": name,
            "algorithm": algorithm,
        })
        return self

    def fulltext(self, columns: Union[str, List[str]], name: Optional[str] = None) -> "Blueprint":
        if isinstance(columns, str):
            columns = [columns]
        self.commands.append({
            "type": "fulltext",
            "columns": columns,
            "name": name,
        })
        return self

    def spatial_index(self, columns: Union[str, List[str]], name: Optional[str] = None) -> "Blueprint":
        if isinstance(columns, str):
            columns = [columns]
        self.commands.append({
            "type": "spatial_index",
            "columns": columns,
            "name": name,
        })
        return self

    def drop_primary(self, name: Optional[str] = None) -> "Blueprint":
        self.commands.append({
            "type": "drop_primary",
            "name": name,
        })
        return self

    def drop_unique(self, name: str) -> "Blueprint":
        self.commands.append({
            "type": "drop_unique",
            "name": name,
        })
        return self

    def drop_index(self, name: str) -> "Blueprint":
        self.commands.append({
            "type": "drop_index",
            "name": name,
        })
        return self

    def drop_fulltext(self, name: str) -> "Blueprint":
        self.commands.append({
            "type": "drop_fulltext",
            "name": name,
        })
        return self

    def drop_spatial_index(self, name: str) -> "Blueprint":
        self.commands.append({
            "type": "drop_spatial_index",
            "name": name,
        })
        return self

    # =========================================================================
    # Foreign Key Methods
    # =========================================================================

    def foreign(
        self,
        columns: Union[str, List[str]],
        name: Optional[str] = None,
    ) -> "ForeignKeyDefinition":
        if isinstance(columns, str):
            columns = [columns]

        definition = ForeignKeyDefinition(self, columns, name)
        self.commands.append({
            "type": "foreign",
            "columns": columns,
            "name": name,
            "definition": definition,
        })
        return definition

    def drop_foreign(self, name: str) -> "Blueprint":
        self.commands.append({
            "type": "drop_foreign",
            "name": name,
        })
        return self

    # =========================================================================
    # Table Commands
    # =========================================================================

    def rename(self, name: str) -> "Blueprint":
        self.commands.append({
            "type": "rename",
            "name": name,
        })
        return self

    def drop(self) -> "Blueprint":
        self.commands.append({
            "type": "drop",
        })
        return self

    def drop_if_exists(self) -> "Blueprint":
        self.commands.append({
            "type": "drop_if_exists",
        })
        return self

    def drop_column(self, columns: Union[str, List[str]]) -> "Blueprint":
        if isinstance(columns, str):
            columns = [columns]
        self.commands.append({
            "type": "drop_column",
            "columns": columns,
        })
        return self

    def rename_column(self, from_: str, to: str) -> "Blueprint":
        self.commands.append({
            "type": "rename_column",
            "from": from_,
            "to": to,
        })
        return self

    # =========================================================================
    # Compilation
    # =========================================================================

    def to_sql(self, action: str = "create") -> List[str]:
        """Compile blueprint to SQL statements."""
        if action == "create":
            return self.grammar.compile_create(self)
        elif action == "drop":
            return self.grammar.compile_drop(self)
        return []

    def get_columns(self) -> List[Column]:
        """Get defined columns."""
        return self.columns

    def get_commands(self) -> List[Dict[str, Any]]:
        """Get table commands."""
        return self.commands


class ForeignKeyDefinition:
    """Fluent foreign key definition."""

    def __init__(self, blueprint: Blueprint, columns: List[str], name: Optional[str] = None) -> None:
        self.blueprint = blueprint
        self.columns = columns
        self.name = name
        self._referenced_table: Optional[str] = None
        self._referenced_columns: List[str] = []
        self._on_delete: Optional[str] = None
        self._on_update: Optional[str] = None

    def references(self, column: Union[str, List[str]]) -> "ForeignKeyDefinition":
        if isinstance(column, str):
            column = [column]
        self._referenced_columns = column
        return self

    def on(self, table: str) -> "ForeignKeyDefinition":
        self._referenced_table = table
        return self

    def on_delete(self, action: str) -> "ForeignKeyDefinition":
        self._on_delete = action
        return self

    def on_update(self, action: str) -> "ForeignKeyDefinition":
        self._on_update = action
        return self

    def cascade_deletes(self) -> "ForeignKeyDefinition":
        return self.on_delete("CASCADE")

    def restrict_deletes(self) -> "ForeignKeyDefinition":
        return self.on_delete("RESTRICT")

    def null_on_delete(self) -> "ForeignKeyDefinition":
        return self.on_delete("SET NULL")


class Schema:
    """
    LaravelPy Schema Builder.

    Provides a database-agnostic way to create and manipulate tables.
    """

    def __init__(self, connection: Connection) -> None:
        self.connection = connection
        self._blueprint_resolver: Optional[Callable] = None

    def create(self, table: str, callback: Callable[[Blueprint], None]) -> None:
        """Create a new table."""
        blueprint = Blueprint(table, self.connection)
        callback(blueprint)
        statements = blueprint.to_sql("create")
        for statement in statements:
            self.connection.unprepared(statement)

    def create_if_not_exists(self, table: str, callback: Callable[[Blueprint], None]) -> bool:
        """Create a table if it doesn't exist."""
        if not self.has_table(table):
            self.create(table, callback)
            return True
        return False

    def drop(self, table: str) -> None:
        """Drop a table."""
        blueprint = Blueprint(table, self.connection)
        blueprint.drop()
        statements = blueprint.to_sql("drop")
        for statement in statements:
            self.connection.unprepared(statement)

    def drop_if_exists(self, table: str) -> None:
        """Drop a table if it exists."""
        if self.has_table(table):
            self.drop(table)

    def table(self, table: str, callback: Callable[[Blueprint], None]) -> None:
        """Modify an existing table."""
        blueprint = Blueprint(table, self.connection)
        callback(blueprint)
        statements = blueprint.to_sql("create")  # ALTER statements
        for statement in statements:
            self.connection.unprepared(statement)

    def has_table(self, table: str) -> bool:
        """Check if a table exists."""
        prefix = self.connection.get_table_prefix()
        full_table = prefix + table if prefix and not table.startswith(prefix) else table

        grammar = self._get_grammar()
        sql = grammar.compile_table_exists()
        bindings = [full_table] if "?" in sql else [self.connection.get_config("database"), full_table]

        result = self.connection.select_one(sql, bindings)
        return result is not None

    def has_column(self, table: str, column: str) -> bool:
        """Check if a column exists."""
        prefix = self.connection.get_table_prefix()
        full_table = prefix + table if prefix and not table.startswith(prefix) else table

        grammar = self._get_grammar()
        sql = grammar.compile_column_exists()

        driver = self.connection.get_config("driver", "mysql")
        if driver == "mysql":
            bindings = [self.connection.get_config("database"), full_table, column]
        elif driver in ("pgsql", "postgres"):
            bindings = [full_table, column]
        else:
            bindings = [full_table]

        result = self.connection.select_one(sql, bindings)
        return result is not None

    def get_columns(self, table: str) -> List[Dict[str, Any]]:
        """Get column listing for a table."""
        # This would be driver-specific
        return []

    def get_column_type(self, table: str, column: str) -> Optional[str]:
        """Get column type."""
        return None

    def _get_grammar(self) -> Grammar:
        driver = self.connection.get_config("driver", "mysql")
        if driver == "mysql":
            return MySqlGrammar()
        elif driver in ("pgsql", "postgres"):
            return PostgresGrammar()
        elif driver == "sqlite":
            return SQLiteGrammar()
        return Grammar()

    def rename(self, from_: str, to: str) -> None:
        """Rename a table."""
        blueprint = Blueprint(from_, self.connection)
        blueprint.rename(to)
        statements = blueprint.to_sql("create")
        for statement in statements:
            self.connection.unprepared(statement)

    def drop_column(self, table: str, columns: Union[str, List[str]]) -> None:
        """Drop columns from a table."""
        if isinstance(columns, str):
            columns = [columns]

        blueprint = Blueprint(table, self.connection)
        blueprint.drop_column(columns)
        statements = blueprint.to_sql("create")
        for statement in statements:
            self.connection.unprepared(statement)


# Convenience function
def schema(connection: Connection) -> Schema:
    """Get a schema builder for a connection."""
    return Schema(connection)