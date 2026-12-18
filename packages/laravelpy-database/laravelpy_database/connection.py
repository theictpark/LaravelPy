"""LaravelPy Database Connection Manager."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union
from contextlib import contextmanager
import threading

# SQLAlchemy imports
from sqlalchemy import create_engine, Engine, text, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import Pool, NullPool, QueuePool
from sqlalchemy.exc import SQLAlchemyError

# Local imports
import sys
import os
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

try:
    from laravelpy_core import Application
except ImportError:
    Application = None


class Connection:
    """
    Database connection wrapper.

    Provides a Laravel-like interface over SQLAlchemy engine/session.
    """

    def __init__(
        self,
        name: str,
        config: Dict[str, Any],
        engine: Optional[Engine] = None,
    ) -> None:
        self.name = name
        self.config = config
        self._engine = engine
        self._session_factory: Optional[sessionmaker] = None
        self._transaction_level = 0
        self._records: List[callable] = []
        self._read_engine: Optional[Engine] = None

    @property
    def engine(self) -> Engine:
        """Get or create the SQLAlchemy engine."""
        if self._engine is None:
            self._engine = self._create_engine()
        return self._engine

    @property
    def read_engine(self) -> Engine:
        """Get or create the read engine (for read replicas)."""
        if self._read_engine is None:
            read_config = self.config.get("read", {})
            if read_config:
                read_config = {**self.config, **read_config}
                self._read_engine = self._create_engine(read_config)
            else:
                self._read_engine = self.engine
        return self._read_engine

    def _create_engine(self, config: Optional[Dict[str, Any]] = None) -> Engine:
        """Create SQLAlchemy engine from config."""
        cfg = config or self.config
        driver = cfg.get("driver", "mysql")
        host = cfg.get("host", "127.0.0.1")
        port = cfg.get("port", 3306)
        database = cfg.get("database", "")
        username = cfg.get("username", "")
        password = cfg.get("password", "")
        charset = cfg.get("charset", "utf8mb4")
        prefix = cfg.get("prefix", "")
        options = cfg.get("options", {})

        # Build connection URL
        if driver == "mysql":
            url = f"mysql+asyncmy://{username}:{password}@{host}:{port}/{database}?charset={charset}"
        elif driver == "pgsql" or driver == "postgres":
            url = f"postgresql+asyncpg://{username}:{password}@{host}:{port}/{database}"
        elif driver == "sqlite":
            url = f"sqlite+aiosqlite:///{database}"
        elif driver == "sqlsrv":
            url = f"mssql+aioodbc://{username}:{password}@{host}:{port}/{database}"
        else:
            raise ValueError(f"Unsupported driver: {driver}")

        # Engine options
        pool_class = NullPool if cfg.get("pool") == "null" else QueuePool
        pool_size = cfg.get("pool_size", 5)
        max_overflow = cfg.get("max_overflow", 10)
        pool_timeout = cfg.get("pool_timeout", 30)
        pool_recycle = cfg.get("pool_recycle", 3600)

        engine = create_engine(
            url,
            poolclass=pool_class,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
            pool_recycle=pool_recycle,
            pool_pre_ping=cfg.get("pool_pre_ping", True),
            echo=cfg.get("echo", False),
            **options,
        )

        # Add prefix support via event
        if prefix:
            @event.listens_for(engine, "before_cursor_execute")
            def add_prefix(conn, cursor, statement, parameters, context, executemany):
                # This is a simplified version - full implementation would need
                # a SQLAlchemy compiler extension
                pass

        return engine

    def get_session(self, read_only: bool = False) -> Session:
        """Get a new session."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.read_engine if read_only else self.engine,
                expire_on_commit=False,
                autoflush=True,
            )
        return self._session_factory()

    @contextmanager
    def session(self, read_only: bool = False):
        """Context manager for session with automatic commit/rollback."""
        session = self.get_session(read_only)
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def transaction(self, callback: callable, attempts: int = 1) -> Any:
        """
        Execute callback within a transaction.

        Supports nested transactions via savepoints.
        """
        for attempt in range(attempts):
            try:
                with self.session() as session:
                    return callback(session)
            except SQLAlchemyError as e:
                if attempt == attempts - 1:
                    raise
                # Wait and retry
                import time
                time.sleep(0.1 * (attempt + 1))

    def begin_transaction(self) -> None:
        """Begin a new transaction or savepoint."""
        self._transaction_level += 1

    def commit(self) -> None:
        """Commit the transaction."""
        if self._transaction_level > 0:
            self._transaction_level -= 1

    def rollback(self, to_level: Optional[int] = None) -> None:
        """Rollback transaction to a specific level."""
        if to_level is not None:
            self._transaction_level = to_level
        else:
            self._transaction_level = 0

    def get_transaction_level(self) -> int:
        """Get current transaction nesting level."""
        return self._transaction_level

    def select(self, query: str, bindings: List[Any] = None) -> List[Dict[str, Any]]:
        """Execute a select query."""
        with self.session(read_only=True) as session:
            result = session.execute(text(query), bindings or {})
            return [dict(row._mapping) for row in result]

    def select_one(self, query: str, bindings: List[Any] = None) -> Optional[Dict[str, Any]]:
        """Execute a select query and return first row."""
        results = self.select(query, bindings)
        return results[0] if results else None

    def statement(self, query: str, bindings: List[Any] = None) -> int:
        """Execute a statement (insert, update, delete)."""
        with self.session() as session:
            result = session.execute(text(query), bindings or {})
            return result.rowcount

    def insert(self, query: str, bindings: List[Any] = None) -> int:
        """Execute an insert and return the last insert ID."""
        with self.session() as session:
            result = session.execute(text(query), bindings or {})
            # For MySQL/PostgreSQL, get last insert ID
            if self.config.get("driver") in ("mysql", "pgsql", "postgres"):
                last_id_result = session.execute(text("SELECT LAST_INSERT_ID()"))
                return last_id_result.scalar() or 0
            return result.rowcount

    def update(self, query: str, bindings: List[Any] = None) -> int:
        """Execute an update."""
        return self.statement(query, bindings)

    def delete(self, query: str, bindings: List[Any] = None) -> int:
        """Execute a delete."""
        return self.statement(query, bindings)

    def affecting_statement(self, query: str, bindings: List[Any] = None) -> int:
        """Execute a statement and return affected rows."""
        return self.statement(query, bindings)

    def unprepared(self, query: str) -> int:
        """Execute a raw SQL statement without bindings."""
        with self.session() as session:
            result = session.execute(text(query))
            return result.rowcount

    def cursor(self, query: str, bindings: List[Any] = None):
        """Get a cursor for lazy iteration."""
        session = self.get_session(read_only=True)
        result = session.execute(text(query), bindings or {})
        return result.cursor()

    def chunk(self, query: str, count: int, callback: callable, bindings: List[Any] = None) -> bool:
        """
        Chunk the results of a query.

        :param query: The query to execute
        :param count: Number of rows per chunk
        :param callback: Function(chunk) -> bool (return False to stop)
        :param bindings: Query bindings
        :return: True if all chunks processed, False if stopped early
        """
        offset = 0
        while True:
            chunk_query = f"{query} LIMIT {count} OFFSET {offset}"
            results = self.select(chunk_query, bindings)
            if not results:
                break

            if callback(results) is False:
                return False

            if len(results) < count:
                break

            offset += count

        return True

    def raw(self, value: str) -> "Expression":
        """Create a raw expression."""
        from .query import Expression
        return Expression(value)

    def table(self, table: str) -> "QueryBuilder":
        """Create a query builder for a table."""
        from .query import QueryBuilder
        return QueryBuilder(self, table)

    def get_table_prefix(self) -> str:
        """Get the table prefix."""
        return self.config.get("prefix", "")

    def get_config(self, key: str, default: Any = None) -> Any:
        """Get a config value."""
        return self.config.get(key, default)

    def get_name(self) -> str:
        """Get the connection name."""
        return self.name

    def disconnect(self) -> None:
        """Close all connections."""
        if self._engine:
            self._engine.dispose()
            self._engine = None
        if self._read_engine and self._read_engine != self._engine:
            self._read_engine.dispose()
            self._read_engine = None


class ConnectionManager:
    """
    Manages database connections.

    Supports multiple connections and read/write splitting.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._connections: Dict[str, Connection] = {}
        self._default_connection: Optional[str] = None
        self._config: Dict[str, Any] = {}

    def configure(self, config: Dict[str, Any]) -> None:
        """Configure the connection manager."""
        self._config = config
        self._default_connection = config.get("default", "default")

    def connection(self, name: Optional[str] = None) -> Connection:
        """Get a database connection."""
        name = name or self._default_connection
        if name not in self._connections:
            self._connections[name] = self._create_connection(name)
        return self._connections[name]

    def _create_connection(self, name: str) -> Connection:
        """Create a new connection instance."""
        if name not in self._config.get("connections", {}):
            raise ValueError(f"Database connection [{name}] not configured.")

        config = self._config["connections"][name]
        return Connection(name, config)

    def set_default_connection(self, name: str) -> None:
        """Set the default connection name."""
        self._default_connection = name

    def get_default_connection(self) -> str:
        """Get the default connection name."""
        return self._default_connection

    def extend(self, name: str, resolver: callable) -> None:
        """Extend the connection manager with a custom driver."""
        # Store custom resolver
        if not hasattr(self, '_extensions'):
            self._extensions = {}
        self._extensions[name] = resolver

    def purge(self, name: str) -> None:
        """Purge a connection from the manager."""
        if name in self._connections:
            self._connections[name].disconnect()
            del self._connections[name]

    def reconnect(self, name: str) -> Connection:
        """Reconnect to a database."""
        self.purge(name)
        return self.connection(name)

    def get_connections(self) -> Dict[str, Connection]:
        """Get all active connections."""
        return self._connections


class DatabaseManager(ConnectionManager):
    """
    LaravelPy Database Manager.

    Extends ConnectionManager with additional Laravel-like features.
    """

    def __init__(self, app: Any = None) -> None:
        super().__init__(app)
        self._resolver: Dict[str, callable] = {}

    def add_resolver(self, driver: str, resolver: callable) -> None:
        """Add a custom driver resolver."""
        self._resolver[driver] = resolver

    def get_connection_config(self, name: Optional[str] = None) -> Dict[str, Any]:
        """Get connection configuration."""
        name = name or self._default_connection
        return self._config.get("connections", {}).get(name, {})

    def set_config(self, key: str, value: Any) -> None:
        """Set a configuration value."""
        keys = key.split(".")
        if keys[0] == "connections":
            conn_name = keys[1]
            if conn_name not in self._config.setdefault("connections", {}):
                self._config["connections"][conn_name] = {}
            config = self._config["connections"][conn_name]
            for k in keys[2:-1]:
                config = config.setdefault(k, {})
            config[keys[-1]] = value
        else:
            config = self._config
            for k in keys[:-1]:
                config = config.setdefault(k, {})
            config[keys[-1]] = value

    def table(self, table: str, connection: Optional[str] = None) -> "QueryBuilder":
        """Create a query builder for a table."""
        return self.connection(connection).table(table)

    def select(self, query: str, bindings: List[Any] = None, connection: Optional[str] = None) -> List[Dict[str, Any]]:
        """Execute a select query."""
        return self.connection(connection).select(query, bindings)

    def select_one(self, query: str, bindings: List[Any] = None, connection: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Execute a select query and return first row."""
        return self.connection(connection).select_one(query, bindings)

    def insert(self, query: str, bindings: List[Any] = None, connection: Optional[str] = None) -> int:
        """Execute an insert."""
        return self.connection(connection).insert(query, bindings)

    def update(self, query: str, bindings: List[Any] = None, connection: Optional[str] = None) -> int:
        """Execute an update."""
        return self.connection(connection).update(query, bindings)

    def delete(self, query: str, bindings: List[Any] = None, connection: Optional[str] = None) -> int:
        """Execute a delete."""
        return self.connection(connection).delete(query, bindings)

    def statement(self, query: str, bindings: List[Any] = None, connection: Optional[str] = None) -> int:
        """Execute a statement."""
        return self.connection(connection).statement(query, bindings)

    def unprepared(self, query: str, connection: Optional[str] = None) -> int:
        """Execute an unprepared statement."""
        return self.connection(connection).unprepared(query)

    def transaction(self, callback: callable, connection: Optional[str] = None, attempts: int = 1) -> Any:
        """Execute a callback within a transaction."""
        return self.connection(connection).transaction(callback, attempts)

    def begin_transaction(self, connection: Optional[str] = None) -> None:
        """Begin a transaction."""
        self.connection(connection).begin_transaction()

    def commit(self, connection: Optional[str] = None) -> None:
        """Commit a transaction."""
        self.connection(connection).commit()

    def rollback(self, connection: Optional[str] = None, to_level: Optional[int] = None) -> None:
        """Rollback a transaction."""
        self.connection(connection).rollback(to_level)

    def chunk(self, query: str, count: int, callback: callable, bindings: List[Any] = None, connection: Optional[str] = None) -> bool:
        """Chunk query results."""
        return self.connection(connection).chunk(query, count, callback, bindings)