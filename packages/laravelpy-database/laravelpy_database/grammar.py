"""LaravelPy Query Grammar - SQL compilation for different databases."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union
import abc


class Grammar(abc.ABC):
    """
    Base SQL Grammar class.

    Compiles query builder components into SQL strings.
    """

    # Wrapper characters for identifiers
    wrapper: Dict[str, str] = {
        "identifier": "`",
        "value": "'",
    }

    # Operators
    operators: List[str] = [
        "=",
        "<",
        ">",
        "<=",
        ">=",
        "<>",
        "!=",
        "<=>",
        "like",
        "like binary",
        "not like",
        "ilike",
        "&",
        "|",
        "^",
        "<<",
        ">>",
        "rlike",
        "regexp",
        "not regexp",
        "~",
        "~*",
        "!~",
        "!~*",
        "similar to",
        "not similar to",
        "not ilike",
        "~~*",
        "!~~*",
    ]

    def __init__(self) -> None:
        self._bindings: Dict[str, List[Any]] = {
            "select": [],
            "from": [],
            "join": [],
            "where": [],
            "having": [],
            "order": [],
            "union": [],
        }

    # =========================================================================
    # Wrapping
    # =========================================================================

    def wrap(self, value: str) -> str:
        """Wrap a single identifier."""
        if value == "*":
            return value

        if "." in value:
            parts = value.split(".", 1)
            return f"{self.wrap(parts[0])}.{self.wrap(parts[1])}"

        wrapper = self.wrapper["identifier"]
        return f"{wrapper}{value}{wrapper}"

    def wrap_table(self, table: str) -> str:
        """Wrap a table name."""
        return self.wrap(table)

    def wrap_column(self, column: str) -> str:
        """Wrap a column name."""
        return self.wrap(column)

    def wrap_value(self, value: str) -> str:
        """Wrap a string value."""
        wrapper = self.wrapper["value"]
        return f"{wrapper}{value}{wrapper}"

    # =========================================================================
    # Select Compilation
    # =========================================================================

    def compile_select(self, query: "QueryBuilder") -> str:
        """Compile a select query."""
        if query._columns is None:
            columns = ["*"]
        else:
            columns = query._columns

        sql = "SELECT "

        if query._distinct:
            sql += "DISTINCT "

        sql += ", ".join(self._wrap_columns(columns))

        if query._from:
            sql += f" FROM {query._from}"

        # Joins
        if query._joins:
            sql += " " + " ".join(self._compile_joins(query))

        # Wheres
        if query._wheres:
            sql += f" WHERE {self._compile_wheres(query)}"

        # Groups
        if query._groups:
            sql += f" GROUP BY {', '.join(self._wrap_columns(query._groups))}"

        # Havings
        if query._havings:
            sql += f" HAVING {self._compile_havings(query)}"

        # Orders
        if query._orders:
            sql += f" ORDER BY {self._compile_orders(query)}"

        # Limit
        if query._limit is not None:
            sql += f" LIMIT {query._limit}"

        # Offset
        if query._offset is not None:
            sql += f" OFFSET {query._offset}"

        # Locks
        if query._for_update:
            sql += " FOR UPDATE"
        elif query._shared_lock:
            sql += " LOCK IN SHARE MODE"

        # Unions
        if query._unions:
            sql += " " + " ".join(self._compile_unions(query))

        return sql

    def _wrap_columns(self, columns: List[str]) -> List[str]:
        """Wrap an array of columns."""
        wrapped = []
        for column in columns:
            if isinstance(column, str):
                # Check for expression
                if "(" in column and ")" in column and not column.startswith("`"):
                    # Could be a function call
                    wrapped.append(column)
                else:
                    wrapped.append(self.wrap_column(column))
            else:
                wrapped.append(str(column))
        return wrapped

    def _compile_joins(self, query: "QueryBuilder") -> List[str]:
        """Compile join clauses."""
        joins = []
        for join in query._joins:
            if join["type"] == "cross":
                joins.append(f"CROSS JOIN {join['table']}")
            else:
                join_sql = f"{join['type'].upper()} JOIN {join['table']}"
                if join.get("where"):
                    # WHERE-style join
                    join_sql += f" ON {self.wrap_column(join['first'])} {join['operator']} {self.wrap_column(join['second'])}"
                else:
                    # ON-style join
                    join_sql += f" ON {self.wrap_column(join['first'])} {join['operator']} {self.wrap_column(join['second'])}"
                joins.append(join_sql)
        return joins

    def _compile_wheres(self, query: "QueryBuilder") -> str:
        """Compile where clauses."""
        wheres = []
        for i, where in enumerate(query._wheres):
            if i == 0:
                # First where doesn't need boolean
                wheres.append(self._compile_where(where, query))
            else:
                wheres.append(f"{where['bool'].upper()} {self._compile_where(where, query)}")
        return " ".join(wheres)

    def _compile_where(self, where: Dict[str, Any], query: "QueryBuilder") -> str:
        """Compile a single where clause."""
        wtype = where.get("type", "basic")

        if wtype == "basic":
            column = self.wrap_column(where["column"])
            operator = where["operator"]
            value = where["value"]

            if value is None:
                if operator in ("=", "<=>"):
                    return f"{column} IS NULL"
                elif operator in ("!=", "<>"):
                    return f"{column} IS NOT NULL"
                else:
                    return f"{column} {operator} NULL"

            if isinstance(value, list):
                # Convert array to placeholders
                placeholders = ", ".join(["?" for _ in value])
                query._bindings["where"].extend(value)
                return f"{column} {operator} ({placeholders})"

            query._bindings["where"].append(value)
            return f"{column} {operator} ?"

        elif wtype == "in":
            column = self.wrap_column(where["column"])
            values = where["values"]
            not_ = where.get("not", False)
            placeholders = ", ".join(["?" for _ in values])
            query._bindings["where"].extend(values)
            op = "NOT IN" if not_ else "IN"
            return f"{column} {op} ({placeholders})"

        elif wtype == "null":
            column = self.wrap_column(where["column"])
            not_ = where.get("not", False)
            return f"{column} {'IS NOT' if not_ else 'IS'} NULL"

        elif wtype == "between":
            column = self.wrap_column(where["column"])
            values = where["values"]
            not_ = where.get("not", False)
            query._bindings["where"].extend(values)
            op = "NOT BETWEEN" if not_ else "BETWEEN"
            return f"{column} {op} ? AND ?"

        elif wtype == "exists":
            subquery = where["query"]
            not_ = where.get("not", False)
            if hasattr(subquery, "to_sql"):
                subquery_sql = subquery.to_sql()
                # Merge bindings
                query._bindings["where"].extend(subquery.get_bindings().get("where", []))
            else:
                subquery_sql = str(subquery)
            op = "NOT EXISTS" if not_ else "EXISTS"
            return f"{op} ({subquery_sql})"

        elif wtype == "raw":
            sql = where["sql"]
            if where.get("bindings"):
                query._bindings["where"].extend(where["bindings"])
            return sql

        elif wtype == "column":
            first = self.wrap_column(where["first"])
            operator = where["operator"]
            second = self.wrap_column(where["second"])
            return f"{first} {operator} {second}"

        elif wtype == "nested":
            subquery = where["query"]
            if hasattr(subquery, "to_sql"):
                subquery_sql = subquery.to_sql()
                query._bindings["where"].extend(subquery.get_bindings().get("where", []))
            else:
                subquery_sql = str(subquery)
            return f"({subquery_sql})"

        return ""

    def _compile_havings(self, query: "QueryBuilder") -> str:
        """Compile having clauses."""
        havings = []
        for i, having in enumerate(query._havings):
            if i == 0:
                havings.append(self._compile_having(having, query))
            else:
                havings.append(f"{having['bool'].upper()} {self._compile_having(having, query)}")
        return " ".join(havings)

    def _compile_having(self, having: Dict[str, Any], query: "QueryBuilder") -> str:
        """Compile a single having clause."""
        htype = having.get("type", "basic")

        if htype == "basic":
            column = self.wrap_column(having["column"])
            operator = having["operator"]
            value = having["value"]

            if value is None:
                if operator in ("=", "<=>"):
                    return f"{column} IS NULL"
                elif operator in ("!=", "<>"):
                    return f"{column} IS NOT NULL"

            query._bindings["having"].append(value)
            return f"{column} {operator} ?"

        elif htype == "raw":
            sql = having["sql"]
            if having.get("bindings"):
                query._bindings["having"].extend(having["bindings"])
            return sql

        elif htype == "between":
            column = self.wrap_column(having["column"])
            values = having["values"]
            not_ = having.get("not", False)
            query._bindings["having"].extend(values)
            op = "NOT BETWEEN" if not_ else "BETWEEN"
            return f"{column} {op} ? AND ?"

        return ""

    def _compile_orders(self, query: "QueryBuilder") -> str:
        """Compile order by clauses."""
        orders = []
        for order in query._orders:
            column, direction = order
            if direction:
                orders.append(f"{self.wrap_column(column)} {direction.upper()}")
            else:
                # Raw order
                orders.append(column)
        return ", ".join(orders)

    def _compile_unions(self, query: "QueryBuilder") -> List[str]:
        """Compile union clauses."""
        unions = []
        for union in query._unions:
            subquery = union["query"]
            all_ = union.get("all", False)
            if hasattr(subquery, "to_sql"):
                subquery_sql = subquery.to_sql()
                query._bindings["union"].extend(subquery.get_bindings().get("select", []))
            else:
                subquery_sql = str(subquery)
            union_type = "UNION ALL" if all_ else "UNION"
            unions.append(f"{union_type} ({subquery_sql})")
        return unions

    # =========================================================================
    # Insert Compilation
    # =========================================================================

    def compile_insert(self, query: "QueryBuilder", columns: List[str], values: List[Dict[str, Any]]) -> str:
        """Compile an insert statement."""
        table = query._from
        if not table:
            raise ValueError("No table specified for insert.")

        wrapped_columns = ", ".join(self._wrap_columns(columns))

        # Build value placeholders
        rows = []
        for row in values:
            placeholders = ", ".join(["?" for _ in columns])
            rows.append(f"({placeholders})")

        values_sql = ", ".join(rows)
        return f"INSERT INTO {table} ({wrapped_columns}) VALUES {values_sql}"

    def compile_insert_get_id(self, query: "QueryBuilder", columns: List[str], values: Dict[str, Any], sequence: Optional[str] = None) -> str:
        """Compile an insert get ID statement."""
        return self.compile_insert(query, columns, [values])

    # =========================================================================
    # Update Compilation
    # =========================================================================

    def compile_update(self, query: "QueryBuilder", values: Dict[str, Any]) -> str:
        """Compile an update statement."""
        table = query._from
        if not table:
            raise ValueError("No table specified for update.")

        columns = []
        for column, value in values.items():
            if isinstance(value, Expression):
                columns.append(f"{self.wrap_column(column)} = {value}")
            else:
                columns.append(f"{self.wrap_column(column)} = ?")
                query._bindings["where"].append(value)

        set_sql = ", ".join(columns)
        sql = f"UPDATE {table} SET {set_sql}"

        if query._wheres:
            sql += f" WHERE {self._compile_wheres(query)}"

        return sql

    # =========================================================================
    # Delete Compilation
    # =========================================================================

    def compile_delete(self, query: "QueryBuilder") -> str:
        """Compile a delete statement."""
        table = query._from
        if not table:
            raise ValueError("No table specified for delete.")

        sql = f"DELETE FROM {table}"

        if query._wheres:
            sql += f" WHERE {self._compile_wheres(query)}"

        return sql

    # =========================================================================
    # Truncate Compilation
    # =========================================================================

    def compile_truncate(self, table: str) -> str:
        """Compile a truncate statement."""
        return f"TRUNCATE TABLE {self.wrap_table(table)}"

    # =========================================================================
    # Schema Compilation (CREATE/DROP TABLE)
    # =========================================================================

    def compile_create(self, blueprint: "Blueprint") -> List[str]:
        """Compile a CREATE TABLE statement."""
        columns = blueprint.get_columns()
        commands = blueprint.get_commands()

        column_sql = ", ".join(self._compile_columns(columns))
        command_sql = ", ".join(self._compile_commands(commands))

        parts = [column_sql]
        if command_sql:
            parts.append(command_sql)

        return [f"CREATE TABLE {self.wrap_table(blueprint.table)} ({', '.join(parts)})"]

    def compile_drop(self, blueprint: "Blueprint") -> List[str]:
        """Compile a DROP TABLE statement."""
        return [f"DROP TABLE {self.wrap_table(blueprint.table)}"]

    def _compile_columns(self, columns: List["Column"]) -> List[str]:
        """Compile column definitions."""
        compiled = []
        for column in columns:
            sql = f"{self.wrap_column(column.name)} {self._get_column_type(column)}"
            compiled.append(sql)
        return compiled

    def _get_column_type(self, column: "Column") -> str:
        """Get SQL column type."""
        from .schema import ColumnType

        type_map = {
            ColumnType.INCREMENTS: "BIGINT UNSIGNED NOT NULL AUTO_INCREMENT",
            ColumnType.BIG_INCREMENTS: "BIGINT UNSIGNED NOT NULL AUTO_INCREMENT",
            ColumnType.INTEGER: "INT",
            ColumnType.BIG_INTEGER: "BIGINT",
            ColumnType.SMALL_INTEGER: "SMALLINT",
            ColumnType.TINY_INTEGER: "TINYINT",
            ColumnType.MEDIUM_INTEGER: "MEDIUMINT",
            ColumnType.UNSIGNED_INTEGER: "INT UNSIGNED",
            ColumnType.UNSIGNED_BIG_INTEGER: "BIGINT UNSIGNED",
            ColumnType.STRING: f"VARCHAR({column.length or 255})",
            ColumnType.TEXT: "TEXT",
            ColumnType.MEDIUM_TEXT: "MEDIUMTEXT",
            ColumnType.LONG_TEXT: "LONGTEXT",
            ColumnType.BINARY: "BLOB",
            ColumnType.BOOLEAN: "TINYINT(1)",
            ColumnType.DATE: "DATE",
            ColumnType.DATE_TIME: "DATETIME",
            ColumnType.DATE_TIME_TZ: "DATETIME",
            ColumnType.TIME: "TIME",
            ColumnType.TIME_TZ: "TIME",
            ColumnType.TIMESTAMP: "TIMESTAMP",
            ColumnType.TIMESTAMP_TZ: "TIMESTAMP",
            ColumnType.YEAR: "YEAR",
            ColumnType.DECIMAL: f"DECIMAL({column.precision or 8}, {column.scale or 2})",
            ColumnType.FLOAT: "FLOAT",
            ColumnType.DOUBLE: "DOUBLE",
            ColumnType.UUID: "CHAR(36)",
            ColumnType.ULID: "CHAR(26)",
            ColumnType.JSON: "JSON",
            ColumnType.JSONB: "JSONB",
            ColumnType.ENUM: f"ENUM({', '.join(column._attributes.get('values', []))})",
            ColumnType.SET: f"SET({', '.join(column._attributes.get('values', []))})",
            ColumnType.FOREIGN_ID: "BIGINT UNSIGNED",
            ColumnType.FOREIGN_ULID: "CHAR(26)",
        }

        col_type = type_map.get(column.type, "VARCHAR(255)")

        # Add modifiers
        modifiers = []
        attrs = column._attributes
        if attrs.get("unsigned") and column.type not in (ColumnType.INCREMENTS, ColumnType.BIG_INCREMENTS, ColumnType.UNSIGNED_INTEGER, ColumnType.UNSIGNED_BIG_INTEGER, ColumnType.FOREIGN_ID):
            modifiers.append("UNSIGNED")
        if attrs.get("auto_increment"):
            modifiers.append("AUTO_INCREMENT")
        if not attrs.get("nullable", False):
            modifiers.append("NOT NULL")
        if attrs.get("default") is not None:
            default = attrs["default"]
            if isinstance(default, str):
                modifiers.append(f"DEFAULT '{default}'")
            else:
                modifiers.append(f"DEFAULT {default}")
        if attrs.get("use_current"):
            modifiers.append("DEFAULT CURRENT_TIMESTAMP")

        if modifiers:
            col_type += " " + " ".join(modifiers)

        return col_type

    def _compile_commands(self, commands: List[Dict[str, Any]]) -> List[str]:
        """Compile table commands (indexes, foreign keys, etc.)."""
        compiled = []
        for cmd in commands:
            cmd_type = cmd.get("type")
            if cmd_type == "primary":
                cols = ", ".join(self.wrap_column(c) for c in cmd["columns"])
                name = cmd.get("name") or "primary"
                compiled.append(f"PRIMARY KEY ({cols})")
            elif cmd_type == "unique":
                cols = ", ".join(self.wrap_column(c) for c in cmd["columns"])
                name = cmd.get("name") or f"unique_{'_'.join(cmd['columns'])}"
                compiled.append(f"UNIQUE KEY {self.wrap(name)} ({cols})")
            elif cmd_type == "index":
                cols = ", ".join(self.wrap_column(c) for c in cmd["columns"])
                name = cmd.get("name") or f"idx_{'_'.join(cmd['columns'])}"
                compiled.append(f"KEY {self.wrap(name)} ({cols})")
            elif cmd_type == "foreign":
                cols = ", ".join(self.wrap_column(c) for c in cmd["columns"])
                definition = cmd.get("definition")
                if definition:
                    ref_cols = ", ".join(self.wrap_column(c) for c in definition._referenced_columns)
                    name = cmd.get("name") or f"fk_{'_'.join(cmd['columns'])}"
                    fk_sql = f"FOREIGN KEY ({cols}) REFERENCES {self.wrap_table(definition._referenced_table)} ({ref_cols})"
                    if definition._on_delete:
                        fk_sql += f" ON DELETE {definition._on_delete}"
                    if definition._on_update:
                        fk_sql += f" ON UPDATE {definition._on_update}"
                    compiled.append(fk_sql)
        return compiled


class MySqlGrammar(Grammar):
    """MySQL Grammar."""

    wrapper = {
        "identifier": "`",
        "value": "'",
    }

    def compile_truncate(self, table: str) -> str:
        """MySQL truncate with foreign key check disable."""
        return f"SET FOREIGN_KEY_CHECKS = 0; TRUNCATE TABLE {self.wrap_table(table)}; SET FOREIGN_KEY_CHECKS = 1;"

    def compile_column_exists(self) -> str:
        """Check if column exists."""
        return "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ? AND COLUMN_NAME = ?"

    def compile_table_exists(self) -> str:
        """Check if table exists."""
        return "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?"


class PostgresGrammar(Grammar):
    """PostgreSQL Grammar."""

    wrapper = {
        "identifier": '"',
        "value": "'",
    }

    operators = Grammar.operators + ["~~", "~~*", "!~~", "!~~*"]

    def compile_truncate(self, table: str) -> str:
        """PostgreSQL truncate with cascade."""
        return f"TRUNCATE TABLE {self.wrap_table(table)} CASCADE"

    def compile_create(self, blueprint: "Blueprint") -> List[str]:
        """Compile a CREATE TABLE statement for PostgreSQL."""
        columns = blueprint.get_columns()
        commands = blueprint.get_commands()

        column_sql = ", ".join(self._compile_columns(columns))
        command_sql = ", ".join(self._compile_commands(commands))

        parts = [column_sql]
        if command_sql:
            parts.append(command_sql)

        return [f"CREATE TABLE {self.wrap_table(blueprint.table)} ({', '.join(parts)})"]

    def compile_drop(self, blueprint: "Blueprint") -> List[str]:
        """Compile a DROP TABLE statement."""
        return [f"DROP TABLE {self.wrap_table(blueprint.table)}"]

    def _get_column_type(self, column: "Column") -> str:
        """Get SQL column type for PostgreSQL."""
        from .schema import ColumnType

        type_map = {
            ColumnType.INCREMENTS: "BIGSERIAL",
            ColumnType.BIG_INCREMENTS: "BIGSERIAL",
            ColumnType.INTEGER: "INTEGER",
            ColumnType.BIG_INTEGER: "BIGINT",
            ColumnType.SMALL_INTEGER: "SMALLINT",
            ColumnType.TINY_INTEGER: "SMALLINT",
            ColumnType.MEDIUM_INTEGER: "INTEGER",
            ColumnType.UNSIGNED_INTEGER: "INTEGER",
            ColumnType.UNSIGNED_BIG_INTEGER: "BIGINT",
            ColumnType.STRING: f"VARCHAR({column.length or 255})",
            ColumnType.TEXT: "TEXT",
            ColumnType.MEDIUM_TEXT: "TEXT",
            ColumnType.LONG_TEXT: "TEXT",
            ColumnType.BINARY: "BYTEA",
            ColumnType.BOOLEAN: "BOOLEAN",
            ColumnType.DATE: "DATE",
            ColumnType.DATE_TIME: "TIMESTAMP",
            ColumnType.DATE_TIME_TZ: "TIMESTAMPTZ",
            ColumnType.TIME: "TIME",
            ColumnType.TIME_TZ: "TIMETZ",
            ColumnType.TIMESTAMP: "TIMESTAMP",
            ColumnType.TIMESTAMP_TZ: "TIMESTAMPTZ",
            ColumnType.YEAR: "INTEGER",
            ColumnType.DECIMAL: f"DECIMAL({column.precision or 8}, {column.scale or 2})",
            ColumnType.FLOAT: "REAL",
            ColumnType.DOUBLE: "DOUBLE PRECISION",
            ColumnType.UUID: "UUID",
            ColumnType.ULID: "CHAR(26)",
            ColumnType.JSON: "JSONB",
            ColumnType.JSONB: "JSONB",
            ColumnType.ENUM: "TEXT",  # ENUM requires custom type in PG
            ColumnType.SET: "TEXT",
            ColumnType.FOREIGN_ID: "BIGINT",
            ColumnType.FOREIGN_ULID: "CHAR(26)",
        }

        col_type = type_map.get(column.type, "VARCHAR(255)")

        # Add modifiers
        modifiers = []
        attrs = column._attributes
        if attrs.get("auto_increment"):
            # SERIAL handles auto increment
            pass
        if not attrs.get("nullable", False):
            modifiers.append("NOT NULL")
        if attrs.get("default") is not None:
            default = attrs["default"]
            if isinstance(default, str):
                modifiers.append(f"DEFAULT '{default}'")
            else:
                modifiers.append(f"DEFAULT {default}")
        if attrs.get("use_current"):
            modifiers.append("DEFAULT CURRENT_TIMESTAMP")

        if modifiers:
            col_type += " " + " ".join(modifiers)

        return col_type

    def compile_column_exists(self) -> str:
        """Check if column exists."""
        return "SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name = ? AND column_name = ?"

    def compile_table_exists(self) -> str:
        """Check if table exists."""
        return "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name = ?"


class SQLiteGrammar(Grammar):
    """SQLite Grammar."""

    wrapper = {
        "identifier": '"',
        "value": "'",
    }

    def compile_truncate(self, table: str) -> str:
        """SQLite truncate (DELETE + reset sequence)."""
        return f"DELETE FROM {self.wrap_table(table)}; DELETE FROM sqlite_sequence WHERE name = {self.wrap_value(table)}"

    def compile_create(self, blueprint: "Blueprint") -> List[str]:
        """Compile a CREATE TABLE statement for SQLite."""
        columns = blueprint.get_columns()
        commands = blueprint.get_commands()

        column_sql = ", ".join(self._compile_columns(columns))
        command_sql = ", ".join(self._compile_commands(commands))

        parts = [column_sql]
        if command_sql:
            parts.append(command_sql)

        return [f"CREATE TABLE {self.wrap_table(blueprint.table)} ({', '.join(parts)})"]

    def compile_drop(self, blueprint: "Blueprint") -> List[str]:
        """Compile a DROP TABLE statement."""
        return [f"DROP TABLE {self.wrap_table(blueprint.table)}"]

    def _get_column_type(self, column: "Column") -> str:
        """Get SQL column type for SQLite."""
        from .schema import ColumnType

        type_map = {
            ColumnType.INCREMENTS: "INTEGER",
            ColumnType.BIG_INCREMENTS: "INTEGER",
            ColumnType.INTEGER: "INTEGER",
            ColumnType.BIG_INTEGER: "INTEGER",
            ColumnType.SMALL_INTEGER: "INTEGER",
            ColumnType.TINY_INTEGER: "INTEGER",
            ColumnType.MEDIUM_INTEGER: "INTEGER",
            ColumnType.UNSIGNED_INTEGER: "INTEGER",
            ColumnType.UNSIGNED_BIG_INTEGER: "INTEGER",
            ColumnType.STRING: f"VARCHAR({column.length or 255})",
            ColumnType.TEXT: "TEXT",
            ColumnType.MEDIUM_TEXT: "TEXT",
            ColumnType.LONG_TEXT: "TEXT",
            ColumnType.BINARY: "BLOB",
            ColumnType.BOOLEAN: "INTEGER",
            ColumnType.DATE: "TEXT",
            ColumnType.DATE_TIME: "TEXT",
            ColumnType.DATE_TIME_TZ: "TEXT",
            ColumnType.TIME: "TEXT",
            ColumnType.TIME_TZ: "TEXT",
            ColumnType.TIMESTAMP: "TEXT",
            ColumnType.TIMESTAMP_TZ: "TEXT",
            ColumnType.YEAR: "INTEGER",
            ColumnType.DECIMAL: f"DECIMAL({column.precision or 8}, {column.scale or 2})",
            ColumnType.FLOAT: "REAL",
            ColumnType.DOUBLE: "REAL",
            ColumnType.UUID: "TEXT",
            ColumnType.ULID: "TEXT",
            ColumnType.JSON: "TEXT",
            ColumnType.JSONB: "TEXT",
            ColumnType.ENUM: "TEXT",
            ColumnType.SET: "TEXT",
            ColumnType.FOREIGN_ID: "INTEGER",
            ColumnType.FOREIGN_ULID: "TEXT",
        }

        col_type = type_map.get(column.type, "TEXT")

        # Add modifiers
        modifiers = []
        attrs = column._attributes
        if attrs.get("auto_increment"):
            modifiers.append("PRIMARY KEY AUTOINCREMENT")
        if not attrs.get("nullable", False):
            modifiers.append("NOT NULL")
        if attrs.get("default") is not None:
            default = attrs["default"]
            if isinstance(default, str):
                modifiers.append(f"DEFAULT '{default}'")
            else:
                modifiers.append(f"DEFAULT {default}")
        if attrs.get("use_current"):
            modifiers.append("DEFAULT CURRENT_TIMESTAMP")

        if modifiers:
            col_type += " " + " ".join(modifiers)

        return col_type

    def compile_column_exists(self) -> str:
        """Check if column exists."""
        return "PRAGMA table_info(?)"

    def compile_table_exists(self) -> str:
        """Check if table exists."""
        return "SELECT name FROM sqlite_master WHERE type='table' AND name = ?"

    def compile_foreign_keys(self) -> str:
        """Get foreign keys."""
        return "PRAGMA foreign_key_list(?)"

    def compile_indexes(self) -> str:
        """Get indexes."""
        return "PRAGMA index_list(?)"