"""LaravelPy Database - Query Builder, ORM, Migrations."""

__version__ = "0.1.0"

# Key classes available for import
from .connection import ConnectionManager, DatabaseManager
from .query import QueryBuilder, Expression
from .grammar import Grammar, MySqlGrammar, PostgresGrammar, SQLiteGrammar
from .schema import Schema, Blueprint, Column, ColumnType
from .migrations import Migrator, Migration
from .eloquent import Model, Collection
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

__all__ = [
    "ConnectionManager",
    "DatabaseManager",
    "QueryBuilder",
    "Expression",
    "Grammar",
    "MySqlGrammar",
    "PostgresGrammar",
    "SQLiteGrammar",
    "Schema",
    "Blueprint",
    "Column",
    "ColumnType",
    "Migrator",
    "Migration",
    "Model",
    "Collection",
    "HasOne",
    "HasMany",
    "BelongsTo",
    "BelongsToMany",
    "MorphTo",
    "MorphOne",
    "MorphMany",
    "MorphToMany",
    "MorphedByMany",
]