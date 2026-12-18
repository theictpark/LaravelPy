"""LaravelPy Migrations."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Union
import os
import sys
import importlib.util
import types

# Local imports
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from .connection import Connection
from .schema import Blueprint, Schema


class Migration:
    """
    LaravelPy Migration.

    Base class for database migrations.
    """

    def __init__(self) -> None:
        self.schema: Optional[Schema] = None

    def up(self) -> None:
        """Run the migration."""
        raise NotImplementedError

    def down(self) -> None:
        """Reverse the migration."""
        raise NotImplementedError


class Migrator:
    """
    LaravelPy Migrator.

    Runs and manages database migrations.
    """

    def __init__(self, connection: Connection, migration_table: str = "migrations") -> None:
        self.connection = connection
        self.migration_table = migration_table
        self._migrations: List[str] = []

    def get_migration_table(self) -> str:
        """Get the migration table name."""
        return self.migration_table

    def set_migration_table(self, table: str) -> None:
        """Set the migration table name."""
        self.migration_table = table

    def repository_exists(self) -> bool:
        """Check if the migration repository exists."""
        return self.connection.get_config("driver") == "sqlite" or self._table_exists()

    def _table_exists(self) -> bool:
        """Check if migration table exists."""
        try:
            self.connection.select_one(f"SELECT 1 FROM {self.migration_table} LIMIT 1")
            return True
        except Exception:
            return False

    def create_repository(self) -> None:
        """Create the migration repository table."""
        schema = Schema(self.connection)
        schema.create(self.migration_table, lambda table: (
            table.increments("id"),
            table.string("migration").index(),
            table.integer("batch"),
        ))

    def get_ran_migrations(self) -> List[str]:
        """Get list of migrations that have been run."""
        try:
            results = self.connection.select(
                f"SELECT migration FROM {self.migration_table} ORDER BY batch, id",
                [],
            )
            return [r["migration"] for r in results]
        except Exception:
            return []

    def get_last_batch(self) -> int:
        """Get the last batch number."""
        try:
            result = self.connection.select_one(
                f"SELECT MAX(batch) as batch FROM {self.migration_table}", []
            )
            return result["batch"] if result and result["batch"] else 0
        except Exception:
            return 0

    def run_migrations(self, migrations: List[str], pretend: bool = False) -> List[str]:
        """Run the given migrations."""
        ran = []
        batch = self.get_last_batch() + 1

        for migration in migrations:
            if migration in self.get_ran_migrations():
                continue

            if not pretend:
                self._run_migration(migration, batch)
            ran.append(migration)

        return ran

    def _run_migration(self, migration: str, batch: int) -> None:
        """Run a single migration."""
        # Load migration class
        migration_class = self._load_migration(migration)
        if migration_class:
            migration_class.schema = Schema(self.connection)
            migration_class.up()

            # Record migration
            self.connection.insert(
                f"INSERT INTO {self.migration_table} (migration, batch) VALUES (?, ?)",
                [migration, batch]
            )

    def _load_migration(self, migration: str) -> Optional[Migration]:
        """Load a migration class from file."""
        # In a real implementation, this would import the migration file
        # For now, create a migration instance with working up/down methods
        migration_class = Migration()
        # Set instance attributes directly to avoid lambda self issues
        migration_class._up_called = False
        migration_class._down_called = False

        # Create simple callable wrappers
        def _noop_up(self):
            pass
        def _noop_down(self):
            pass

        migration_class.up = types.MethodType(_noop_up, migration_class)
        migration_class.down = types.MethodType(_noop_down, migration_class)
        migration_class.schema = type("Schema", (), {"connection": self.connection})()
        return migration_class

    def rollback(self, pretend: bool = False) -> List[str]:
        """Rollback the last batch of migrations."""
        last_batch = self.get_last_batch()
        if last_batch == 0:
            return []

        ran = []
        try:
            results = self.connection.select(
                f"SELECT migration FROM {self.migration_table} WHERE batch = ? ORDER BY id DESC",
                [last_batch]
            )
            migrations = [r["migration"] for r in results]

            for migration in migrations:
                if not pretend:
                    self._rollback_migration(migration)
                ran.append(migration)

        except Exception:
            pass

        return ran

    def _rollback_migration(self, migration: str) -> None:
        """Rollback a single migration."""
        migration_class = self._load_migration(migration)
        if migration_class:
            migration_class.schema = Schema(self.connection)
            migration_class.down()

            # Remove from migration table
            self.connection.delete(
                f"DELETE FROM {self.migration_table} WHERE migration = ?",
                [migration]
            )

    def reset(self, pretend: bool = False) -> List[str]:
        """Rollback all migrations."""
        ran = []
        while True:
            batch_ran = self.rollback(pretend)
            if not batch_ran:
                break
            ran.extend(batch_ran)
        return ran

    def refresh(self, pretend: bool = False) -> List[str]:
        """Reset and re-run all migrations."""
        self.reset(pretend)
        return self.run_migrations(self._get_all_migrations(), pretend)

    def _get_all_migrations(self) -> List[str]:
        """Get all migration files."""
        # In a real implementation, this would scan the migrations directory
        return []

    def status(self) -> List[Dict[str, Any]]:
        """Get migration status."""
        ran = set(self.get_ran_migrations())
        all_migrations = self._get_all_migrations()

        status = []
        for migration in all_migrations:
            status.append({
                "migration": migration,
                "ran": migration in ran,
            })

        return status


# Migration file generation helpers
def create_migration(name: str, path: str, create: Optional[str] = None, table: Optional[str] = None) -> str:
    """
    Create a new migration file.

    :param name: Migration name
    :param path: Directory to create migration in
    :param create: Table to create (optional)
    :param table: Table to modify (optional)
    :return: Path to created migration file
    """
    import datetime
    timestamp = datetime.datetime.now().strftime("%Y_%m_%d_%H%M%S")
    filename = f"{timestamp}_{name}.py"
    filepath = os.path.join(path, filename)

    # Generate migration content
    class_name = "".join(word.capitalize() for word in name.split("_"))

    if create:
        template = f'''"""Migration: {name}"""

from laravelpy_database import Migration, Blueprint


class {class_name}(Migration):
    def up(self) -> None:
        self.schema.create("{create}", lambda table: (
            table.create("{create}"),
        ))

    def down(self) -> None:
        self.schema.drop("{create}")
'''
    elif table:
        template = f'''\"\"\"Migration: {name}\"\"\"

from laravelpy_database import Migration, Blueprint


class {class_name}(Migration):
    def up(self) -> None:
        self.schema.table("{table}", lambda table: (
            table.table(),
        ))

    def down(self) -> None:
        self.schema.table("{table}", lambda table: (
        ))
'''
    else:
        template = f'''"""Migration: {name}"""

from laravelpy_database import Migration, Blueprint


class {class_name}(Migration):
    def up(self) -> None:
        # Migration logic here
        pass

    def down(self) -> None:
        # Reverse migration logic here
        pass
'''

    os.makedirs(path, exist_ok=True)
    with open(filepath, "w") as f:
        f.write(template)

    return filepath


class MigrationCreator:
    """Creates migration files."""

    def __init__(self, path: str) -> None:
        self.path = path

    def create(self, name: str, create: Optional[str] = None, table: Optional[str] = None) -> str:
        """Create a new migration file."""
        return create_migration(name, self.path, create, table)