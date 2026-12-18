"""Tests for LaravelPy Schema Builder and Blueprint."""

import pytest
from unittest.mock import Mock, MagicMock

from laravelpy_database import (
    Blueprint, Schema, Column, ColumnType, Grammar,
    MySqlGrammar, PostgresGrammar, SQLiteGrammar
)
from laravelpy_database.connection import Connection


class MockConnection:
    """Mock database connection for testing."""

    def __init__(self):
        self._table_prefix = ""
        self._grammar = Grammar()

    def get_table_prefix(self):
        return self._table_prefix

    def get_config(self, key, default=None):
        if key == "grammar":
            return self._grammar
        return default

    def select(self, sql, bindings):
        return []

    def insert(self, sql, bindings):
        return 1

    def update(self, sql, bindings):
        return 1

    def delete(self, sql, bindings):
        return 1

    def cursor(self, sql, bindings):
        return []

    def unprepared(self, sql):
        pass

    def raw(self, sql):
        from laravelpy_database.query import Expression
        return Expression(sql)


class TestColumn:
    """Test Column class."""

    def test_column_creation(self):
        """Test creating a column."""
        col = Column("name", ColumnType.STRING, length=255)
        assert col.name == "name"
        assert col.type == ColumnType.STRING
        assert col.length == 255

    def test_column_modifiers(self):
        """Test column modifiers."""
        col = Column("email", ColumnType.STRING)
        col.nullable().default("test@example.com").unsigned()
        assert col._attributes["nullable"] is True
        assert col._attributes["default"] == "test@example.com"
        assert col._attributes["unsigned"] is True

    def test_column_indexes(self):
        """Test column indexes."""
        col = Column("id", ColumnType.INTEGER)
        col.primary()
        assert col._index == "primary"

        col2 = Column("email", ColumnType.STRING)
        col2.unique()
        assert col2._index == "unique"

        col3 = Column("name", ColumnType.STRING)
        col3.index("idx_name")
        assert col3._index == "index"
        assert col3._attributes["index_name"] == "idx_name"

    def test_column_foreign_key(self):
        """Test foreign key definition."""
        col = Column("user_id", ColumnType.UNSIGNED_INTEGER)
        col.references("id").on("users").on_delete("CASCADE")
        assert col._foreign is not None
        assert col._foreign["column"] == "id"
        assert col._foreign["table"] == "users"
        assert col._foreign["on_delete"] == "CASCADE"


class TestBlueprint:
    """Test Blueprint class."""

    def setup_method(self):
        """Setup for each test."""
        self.connection = MockConnection()
        self.blueprint = Blueprint("users", self.connection)

    def test_increments(self):
        """Test increments column."""
        col = self.blueprint.increments("id")
        assert col.name == "id"
        assert col.type == ColumnType.INCREMENTS
        assert col._attributes["auto_increment"] is True
        assert col._index == "primary"

    def test_big_increments(self):
        """Test big_increments column."""
        col = self.blueprint.big_increments("id")
        assert col.type == ColumnType.BIG_INCREMENTS

    def test_id_alias(self):
        """Test id alias for big_increments."""
        col = self.blueprint.id()
        assert col.type == ColumnType.BIG_INCREMENTS

    def test_string(self):
        """Test string column."""
        col = self.blueprint.string("name", 100)
        assert col.name == "name"
        assert col.type == ColumnType.STRING
        assert col.length == 100

    def test_text(self):
        """Test text column."""
        col = self.blueprint.text("description")
        assert col.type == ColumnType.TEXT

    def test_integer(self):
        """Test integer column."""
        col = self.blueprint.integer("count")
        assert col.type == ColumnType.INTEGER

    def test_boolean(self):
        """Test boolean column."""
        col = self.blueprint.boolean("is_active")
        assert col.type == ColumnType.BOOLEAN

    def test_timestamp(self):
        """Test timestamp column."""
        col = self.blueprint.timestamp("created_at")
        assert col.type == ColumnType.TIMESTAMP

    def test_timestamps(self):
        """Test timestamps method."""
        cols = self.blueprint.timestamps()
        assert len(cols) == 2
        assert cols[0].name == "created_at"
        assert cols[1].name == "updated_at"
        assert cols[0].type == ColumnType.TIMESTAMP
        assert cols[1].type == ColumnType.TIMESTAMP

    def test_timestamps_tz(self):
        """Test timestamps_tz method."""
        cols = self.blueprint.timestamps_tz()
        assert len(cols) == 2
        assert cols[0].type == ColumnType.TIMESTAMP_TZ
        assert cols[1].type == ColumnType.TIMESTAMP_TZ

    def test_soft_deletes(self):
        """Test soft deletes column."""
        col = self.blueprint.soft_deletes()
        assert col.name == "deleted_at"
        assert col.type == ColumnType.TIMESTAMP_TZ
        assert col._attributes["nullable"] is True
        assert col._attributes.get("soft_delete") is True

    def test_json(self):
        """Test json column."""
        col = self.blueprint.json("settings")
        assert col.type == ColumnType.JSON

    def test_uuid(self):
        """Test uuid column."""
        col = self.blueprint.uuid("uuid")
        assert col.type == ColumnType.UUID

    def test_ulid(self):
        """Test ulid column."""
        col = self.blueprint.ulid("ulid")
        assert col.type == ColumnType.ULID

    def test_foreign_id(self):
        """Test foreign_id column."""
        col = self.blueprint.foreign_id("user_id")
        assert col.type == ColumnType.FOREIGN_ID
        assert col._attributes["unsigned"] is True

    def test_morphs(self):
        """Test morphs columns."""
        cols = self.blueprint.morphs("imageable")
        assert len(cols) == 2
        assert cols[0].name == "imageable_id"
        assert cols[1].name == "imageable_type"

    def test_index(self):
        """Test index command."""
        self.blueprint.index("email")
        assert len(self.blueprint.commands) == 1
        assert self.blueprint.commands[0]["type"] == "index"
        assert self.blueprint.commands[0]["columns"] == ["email"]

    def test_unique(self):
        """Test unique command."""
        self.blueprint.unique(["email", "username"])
        assert len(self.blueprint.commands) == 1
        assert self.blueprint.commands[0]["type"] == "unique"
        assert self.blueprint.commands[0]["columns"] == ["email", "username"]

    def test_primary(self):
        """Test primary key command."""
        self.blueprint.primary("id")
        assert len(self.blueprint.commands) == 1
        assert self.blueprint.commands[0]["type"] == "primary"

    def test_foreign(self):
        """Test foreign key command."""
        fk = self.blueprint.foreign("user_id").references("id").on("users")
        assert fk._referenced_table == "users"
        assert fk._referenced_columns == ["id"]

    def test_drop_column(self):
        """Test drop column command."""
        self.blueprint.drop_column("old_column")
        assert len(self.blueprint.commands) == 1
        assert self.blueprint.commands[0]["type"] == "drop_column"
        assert self.blueprint.commands[0]["columns"] == ["old_column"]

    def test_rename_column(self):
        """Test rename column command."""
        self.blueprint.rename_column("old_name", "new_name")
        assert len(self.blueprint.commands) == 1
        assert self.blueprint.commands[0]["type"] == "rename_column"
        assert self.blueprint.commands[0]["from"] == "old_name"
        assert self.blueprint.commands[0]["to"] == "new_name"


class TestSchema:
    """Test Schema class."""

    def setup_method(self):
        """Setup for each test."""
        self.connection = MockConnection()
        self.schema = Schema(self.connection)

    def test_has_table(self):
        """Test has_table method."""
        # Mock select_one to return a result
        self.connection.select_one = Mock(return_value={"name": "users"})
        assert self.schema.has_table("users") is True

        self.connection.select_one = Mock(return_value=None)
        assert self.schema.has_table("users") is False

    def test_create_table(self):
        """Test creating a table."""
        self.connection.unprepared = Mock()
        self.schema.create("users", lambda table: (
            table.increments("id"),
            table.string("name"),
            table.string("email"),
            table.timestamps(),
        ))
        assert self.connection.unprepared.called

    def test_drop_table(self):
        """Test dropping a table."""
        self.connection.unprepared = Mock()
        self.schema.drop("users")
        assert self.connection.unprepared.called

    def test_rename_table(self):
        """Test renaming a table."""
        self.connection.unprepared = Mock()
        self.schema.rename("users", "customers")
        assert self.connection.unprepared.called

    def test_drop_column(self):
        """Test dropping a column."""
        self.connection.unprepared = Mock()
        self.schema.drop_column("users", "old_column")
        assert self.connection.unprepared.called


class TestGrammar:
    """Test Grammar classes."""

    def setup_method(self):
        """Setup for each test."""
        self.mysql_grammar = MySqlGrammar()
        self.postgres_grammar = PostgresGrammar()
        self.sqlite_grammar = SQLiteGrammar()

    def test_mysql_wrapper(self):
        """Test MySQL identifier wrapper."""
        assert self.mysql_grammar.wrap("users") == "`users`"
        assert self.mysql_grammar.wrap_table("users") == "`users`"
        assert self.mysql_grammar.wrap_column("name") == "`name`"

    def test_postgres_wrapper(self):
        """Test PostgreSQL identifier wrapper."""
        assert self.postgres_grammar.wrap("users") == '"users"'
        assert self.postgres_grammar.wrap_table("users") == '"users"'
        assert self.postgres_grammar.wrap_column("name") == '"name"'

    def test_sqlite_wrapper(self):
        """Test SQLite identifier wrapper."""
        assert self.sqlite_grammar.wrap("users") == '"users"'

    def test_mysql_truncate(self):
        """Test MySQL truncate compilation."""
        sql = self.mysql_grammar.compile_truncate("users")
        assert "TRUNCATE TABLE `users`" in sql
        assert "FOREIGN_KEY_CHECKS" in sql

    def test_postgres_truncate(self):
        """Test PostgreSQL truncate compilation."""
        sql = self.postgres_grammar.compile_truncate("users")
        assert "TRUNCATE TABLE" in sql
        assert "CASCADE" in sql

    def test_sqlite_truncate(self):
        """Test SQLite truncate compilation."""
        sql = self.sqlite_grammar.compile_truncate("users")
        assert "DELETE FROM" in sql
        assert "sqlite_sequence" in sql


if __name__ == "__main__":
    pytest.main([__file__, "-v"])