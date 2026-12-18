"""Tests for LaravelPy Migrations."""

import pytest
from unittest.mock import Mock, MagicMock

from laravelpy_database import Migrator, Migration
from laravelpy_database.connection import Connection
from laravelpy_database.schema import Schema


class MockConnection:
    """Mock database connection for testing."""

    def __init__(self):
        self._table_prefix = ""
        self._grammar = None
        self._results = []
        self._prepared = []

    def get_table_prefix(self):
        return self._table_prefix

    def get_config(self, key, default=None):
        if key == "driver":
            return "sqlite"
        if key == "grammar":
            if self._grammar is None:
                from laravelpy_database.grammar import SQLiteGrammar
                self._grammar = SQLiteGrammar()
            return self._grammar
        return default

    def select(self, sql, bindings):
        return self._results.pop(0) if self._results else []

    def select_one(self, sql, bindings):
        results = self.select(sql, bindings)
        return results[0] if results else None

    def insert(self, sql, bindings):
        self._prepared.append(("insert", sql, bindings))
        return 1

    def update(self, sql, bindings):
        self._prepared.append(("update", sql, bindings))
        return 1

    def delete(self, sql, bindings):
        self._prepared.append(("delete", sql, bindings))
        return 1

    def cursor(self, sql, bindings):
        return []

    def unprepared(self, sql):
        self._prepared.append(("unprepared", sql, None))

    def raw(self, sql):
        from laravelpy_database.query import Expression
        return Expression(sql)

    def set_results(self, results):
        """Set mock results for select queries."""
        self._results = results if isinstance(results, list) else [results]


class TestMigration:
    """Test Migration base class."""

    def test_migration_base(self):
        """Test migration base class."""
        migration = Migration()
        assert hasattr(migration, 'schema')

    def test_up_not_implemented(self):
        """Test that up() raises NotImplementedError."""
        migration = Migration()
        with pytest.raises(NotImplementedError):
            migration.up()

    def test_down_not_implemented(self):
        """Test that down() raises NotImplementedError."""
        migration = Migration()
        with pytest.raises(NotImplementedError):
            migration.down()


class TestMigrator:
    """Test Migrator class."""

    def setup_method(self):
        """Setup for each test."""
        self.connection = MockConnection()
        self.migrator = Migrator(self.connection, "migrations")

    def test_repository_exists_sqlite(self):
        """Test repository_exists for SQLite."""
        # SQLite doesn't need the table to exist check
        assert self.migrator.repository_exists() is True

    def test_create_repository(self):
        """Test creating migration repository."""
        self.migrator.create_repository()
        assert len(self.connection._prepared) == 1
        assert "CREATE TABLE" in self.connection._prepared[0][1]

    def test_get_ran_migrations(self):
        """Test getting run migrations."""
        self.connection.set_results([
            [{"migration": "2024_01_01_000000_create_users_table", "batch": 1}],
        ])
        ran = self.migrator.get_ran_migrations()
        assert len(ran) == 1
        assert ran[0] == "2024_01_01_000000_create_users_table"

    def test_get_last_batch(self):
        """Test getting last batch number."""
        self.connection.set_results([
            [{"batch": 1}],
        ])
        batch = self.migrator.get_last_batch()
        assert batch == 1

    def test_run_migrations(self):
        """Test running migrations."""
        self.connection.set_results([[], {"batch": 1}])  # For get_ran_migrations, get_last_batch
        ran = self.migrator.run_migrations(["2024_01_01_000000_create_users_table"])
        assert len(ran) == 1
        assert ran[0] == "2024_01_01_000000_create_users_table"
        # Should have inserted into migrations table
        inserts = [p for p in self.connection._prepared if p[0] == "insert"]
        assert len(inserts) == 1

    def test_rollback(self):
        """Test rolling back migrations."""
        self.connection.set_results([
            [{"batch": 1}],  # get_last_batch
            [{"migration": "2024_01_01_000000_create_users_table"}],  # migrations for batch 1
        ])
        rolled = self.migrator.rollback()
        assert len(rolled) == 1

    def test_reset(self):
        """Test resetting all migrations."""
        self.connection.set_results([
            [{"batch": 2}],  # get_last_batch (first call)
            [{"migration": "2024_01_02_000000_create_posts_table"}],  # migrations for batch 2
            [{"batch": 1}],  # get_last_batch (second call)
            [{"migration": "2024_01_01_000000_create_users_table"}],  # migrations for batch 1
        ])
        ran = self.migrator.reset()
        assert len(ran) == 2

    def test_status(self):
        """Test migration status."""
        self.connection.set_results([[]])
        status = self.migrator.status()
        assert isinstance(status, list)

    def test_pretend_mode(self):
        """Test pretend mode doesn't execute."""
        self.connection.set_results([[], {"batch": 1}])
        ran = self.migrator.run_migrations(
            ["2024_01_01_000000_create_users_table"],
            pretend=True
        )
        assert len(ran) == 1
        # No inserts should have happened
        inserts = [p for p in self.connection._prepared if p[0] == "insert"]
        assert len(inserts) == 0


class TestCreateMigration:
    """Test migration file creation."""

    def test_create_migration_basic(self, tmp_path):
        """Test creating a basic migration file."""
        from laravelpy_database.migrations import create_migration

        filepath = create_migration("create_users_table", str(tmp_path))
        assert filepath.endswith("create_users_table.py")
        assert "class CreateUsersTable" in open(filepath).read()

    def test_create_migration_with_create(self, tmp_path):
        """Test creating migration with table creation."""
        from laravelpy_database.migrations import create_migration

        filepath = create_migration("create_users_table", str(tmp_path), create="users")
        content = open(filepath).read()
        assert "table.create" in content
        assert '"users"' in content

    def test_create_migration_with_table(self, tmp_path):
        """Test creating migration with table modification."""
        from laravelpy_database.migrations import create_migration

        filepath = create_migration("add_email_to_users", str(tmp_path), table="users")
        content = open(filepath).read()
        assert "table.table" in content
        assert '"users"' in content


class TestMigrationCreator:
    """Test MigrationCreator class."""

    def test_migration_creator(self, tmp_path):
        """Test MigrationCreator."""
        from laravelpy_database.migrations import MigrationCreator

        creator = MigrationCreator(str(tmp_path))
        filepath = creator.create("test_migration")
        assert "test_migration" in filepath

        filepath = creator.create("create_posts", create="posts")
        content = open(filepath).read()
        assert "table.create" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])