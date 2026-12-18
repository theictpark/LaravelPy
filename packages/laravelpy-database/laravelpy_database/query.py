"""LaravelPy Query Builder."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Union, Tuple, Iterable
import copy

# Local imports
import sys
import os
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from .connection import Connection
from .grammar import Grammar


class Expression:
    """
    Raw SQL expression.

    Used to inject raw SQL into queries safely.
    """

    def __init__(self, value: str) -> None:
        self.value = value

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"Expression({self.value!r})"


class QueryBuilder:
    """
    LaravelPy Query Builder.

    Provides a fluent interface for building and executing database queries.
    """

    # Connection
    connection: Connection
    grammar: Grammar

    def __init__(self, connection: Connection, table: Optional[str] = None, grammar: Optional[Grammar] = None) -> None:
        self.connection = connection
        self.grammar = grammar or connection.get_config("grammar", Grammar())

        # Query components (instance attributes)
        self._columns: Optional[List[str]] = None
        self._distinct: bool = False
        self._from: Optional[str] = None
        self._joins: List[Dict[str, Any]] = []
        self._wheres: List[Dict[str, Any]] = []
        self._groups: List[str] = []
        self._havings: List[Dict[str, Any]] = []
        self._orders: List[Tuple[str, str]] = []
        self._limit: Optional[int] = None
        self._offset: Optional[int] = None
        self._unions: List[Dict[str, Any]] = []
        self._union_limit: Optional[int] = None
        self._union_offset: Optional[int] = None
        self._union_orders: List[Tuple[str, str]] = []
        self._bindings: Dict[str, List[Any]] = {
            "select": [],
            "from": [],
            "join": [],
            "where": [],
            "having": [],
            "order": [],
            "union": [],
        }
        self._lock: Optional[str] = None
        self._for_update: bool = False
        self._shared_lock: bool = False

        # Aggregates
        self._aggregate_function: Optional[str] = None

        # Pagination
        self._paginate: Optional[int] = None
        self._page: int = 1
        self._page_name: str = "page"

        if table:
            self.from_(table)

    # =========================================================================
    # Select / Columns
    # =========================================================================

    def select(self, *columns: Union[str, Expression]) -> "QueryBuilder":
        """Set the select columns."""
        self._columns = []
        self._bindings["select"] = []

        for column in columns:
            if isinstance(column, Expression):
                self._columns.append(str(column))
            else:
                self._columns.append(column)

        return self

    def add_select(self, *columns: Union[str, Expression]) -> "QueryBuilder":
        """Add columns to the select clause."""
        if self._columns is None:
            self._columns = []

        for column in columns:
            if isinstance(column, Expression):
                self._columns.append(str(column))
            else:
                self._columns.append(column)

        return self

    def distinct(self, flag: bool = True) -> "QueryBuilder":
        """Set the query to return distinct results."""
        self._distinct = flag
        return self

    # =========================================================================
    # From / Table
    # =========================================================================

    def from_(self, table: Union[str, "QueryBuilder", Expression], alias: Optional[str] = None) -> "QueryBuilder":
        """Set the from clause."""
        if isinstance(table, QueryBuilder):
            # Subquery
            subquery = table.to_sql()
            self._from = f"({subquery})"
            self._bindings["from"] = table.get_bindings()["select"]
        elif isinstance(table, Expression):
            self._from = str(table)
        else:
            self._from = self._wrap_table(table)
            if alias:
                self._from += f" AS {self.grammar.wrap(alias)}"

        return self

    def _wrap_table(self, table: str) -> str:
        """Wrap table name with prefix if needed."""
        prefix = self.connection.get_table_prefix()
        if prefix and not table.startswith(prefix):
            table = prefix + table
        return self.grammar.wrap_table(table)

    # =========================================================================
    # Joins
    # =========================================================================

    def join(
        self,
        table: str,
        first: str,
        operator: str,
        second: str,
        type: str = "inner",
        where: bool = False,
    ) -> "QueryBuilder":
        """Add a join clause."""
        return self._join(type, table, first, operator, second, where)

    def left_join(self, table: str, first: str, operator: str, second: str) -> "QueryBuilder":
        """Add a left join clause."""
        return self._join("left", table, first, operator, second)

    def right_join(self, table: str, first: str, operator: str, second: str) -> "QueryBuilder":
        """Add a right join clause."""
        return self._join("right", table, first, operator, second)

    def cross_join(self, table: str) -> "QueryBuilder":
        """Add a cross join clause."""
        return self._join("cross", table, "", "", "")

    def _join(
        self,
        type: str,
        table: str,
        first: str,
        operator: str,
        second: str,
        where: bool = False,
    ) -> "QueryBuilder":
        """Internal method to add a join."""
        join = {
            "type": type,
            "table": self._wrap_table(table),
            "first": first,
            "operator": operator,
            "second": second,
            "where": where,
            "bool": "and",
        }
        self._joins.append(join)
        return self

    def join_where(
        self,
        table: str,
        first: str,
        operator: str,
        second: str,
        type: str = "inner",
    ) -> "QueryBuilder":
        """Add a join clause with a where condition."""
        return self._join(type, table, first, operator, second, where=True)

    # =========================================================================
    # Where Clauses
    # =========================================================================

    def where(
        self,
        column: str,
        operator: str = "=",
        value: Any = None,
        boolean: str = "and",
    ) -> "QueryBuilder":
        """Add a where clause."""
        # Handle flexible signatures: where(column, value), where(column, operator, value)
        if value is None:
            value = operator
            operator = "="

        # Handle closures for nested where
        if callable(value):
            query = self.__class__(self.connection)
            value(query)
            where = {
                "type": "nested",
                "query": query,
                "bool": boolean,
            }
        else:
            where = {
                "type": "basic",
                "column": column,
                "operator": operator,
                "value": value,
                "bool": boolean,
            }

        self._wheres.append(where)
        return self

    def or_where(self, column: str, operator: str = "=", value: Any = None) -> "QueryBuilder":
        """Add an OR where clause."""
        return self.where(column, operator, value, "or")

    def where_in(self, column: str, values: List[Any], boolean: str = "and", not_: bool = False) -> "QueryBuilder":
        """Add a where in clause."""
        where = {
            "type": "in",
            "column": column,
            "values": values,
            "bool": boolean,
            "not": not_,
        }
        self._wheres.append(where)
        return self

    def where_not_in(self, column: str, values: List[Any], boolean: str = "and") -> "QueryBuilder":
        """Add a where not in clause."""
        return self.where_in(column, values, boolean, not_=True)

    def where_null(self, column: str, boolean: str = "and", not_: bool = False) -> "QueryBuilder":
        """Add a where null clause."""
        where = {
            "type": "null",
            "column": column,
            "bool": boolean,
            "not": not_,
        }
        self._wheres.append(where)
        return self

    def where_not_null(self, column: str, boolean: str = "and") -> "QueryBuilder":
        """Add a where not null clause."""
        return self.where_null(column, boolean, not_=True)

    def where_between(self, column: str, values: List[Any], boolean: str = "and", not_: bool = False) -> "QueryBuilder":
        """Add a where between clause."""
        where = {
            "type": "between",
            "column": column,
            "values": values,
            "bool": boolean,
            "not": not_,
        }
        self._wheres.append(where)
        return self

    def where_not_between(self, column: str, values: List[Any], boolean: str = "and") -> "QueryBuilder":
        """Add a where not between clause."""
        return self.where_between(column, values, boolean, not_=True)

    def where_exists(self, query: Union["QueryBuilder", Callable], boolean: str = "and", not_: bool = False) -> "QueryBuilder":
        """Add a where exists clause."""
        if callable(query):
            q = self.__class__(self.connection)
            query(q)
            query = q

        where = {
            "type": "exists",
            "query": query,
            "bool": boolean,
            "not": not_,
        }
        self._wheres.append(where)
        return self

    def where_not_exists(self, query: Union["QueryBuilder", Callable], boolean: str = "and") -> "QueryBuilder":
        """Add a where not exists clause."""
        return self.where_exists(query, boolean, not_=True)

    def where_raw(self, sql: str, bindings: List[Any] = None, boolean: str = "and") -> "QueryBuilder":
        """Add a raw where clause."""
        where = {
            "type": "raw",
            "sql": sql,
            "bindings": bindings or [],
            "bool": boolean,
        }
        self._wheres.append(where)
        return self

    def or_where_raw(self, sql: str, bindings: List[Any] = None) -> "QueryBuilder":
        """Add a raw OR where clause."""
        return self.where_raw(sql, bindings, "or")

    def where_column(self, first: str, operator: str = "=", second: str = None, boolean: str = "and") -> "QueryBuilder":
        """Add a where column clause."""
        if second is None:
            second = operator
            operator = "="

        where = {
            "type": "column",
            "first": first,
            "operator": operator,
            "second": second,
            "bool": boolean,
        }
        self._wheres.append(where)
        return self

    def or_where_column(self, first: str, operator: str = "=", second: str = None) -> "QueryBuilder":
        """Add an OR where column clause."""
        return self.where_column(first, operator, second, "or")

    def where_date(self, column: str, operator: str, value: Any = None, boolean: str = "and") -> "QueryBuilder":
        """Add a where date clause."""
        return self.where(f"DATE({column})", operator, value, boolean)

    def where_time(self, column: str, operator: str, value: Any = None, boolean: str = "and") -> "QueryBuilder":
        """Add a where time clause."""
        return self.where(f"TIME({column})", operator, value, boolean)

    def where_day(self, column: str, operator: str, value: Any = None, boolean: str = "and") -> "QueryBuilder":
        """Add a where day clause."""
        return self.where(f"DAY({column})", operator, value, boolean)

    def where_month(self, column: str, operator: str, value: Any = None, boolean: str = "and") -> "QueryBuilder":
        """Add a where month clause."""
        return self.where(f"MONTH({column})", operator, value, boolean)

    def where_year(self, column: str, operator: str, value: Any = None, boolean: str = "and") -> "QueryBuilder":
        """Add a where year clause."""
        return self.where(f"YEAR({column})", operator, value, boolean)

    def where_nested(self, callback: Callable[["QueryBuilder"], None], boolean: str = "and") -> "QueryBuilder":
        """Add a nested where clause."""
        query = self.__class__(self.connection)
        callback(query)
        where = {
            "type": "nested",
            "query": query,
            "bool": boolean,
        }
        self._wheres.append(where)
        return self

    def or_where_nested(self, callback: Callable[["QueryBuilder"], None]) -> "QueryBuilder":
        """Add an OR nested where clause."""
        return self.where_nested(callback, "or")

    # =========================================================================
    # Group By / Having
    # =========================================================================

    def group_by(self, *columns: str) -> "QueryBuilder":
        """Add group by columns."""
        self._groups.extend(columns)
        return self

    def group_by_raw(self, sql: str) -> "QueryBuilder":
        """Add a raw group by clause."""
        self._groups.append(sql)
        return self

    def having(self, column: str, operator: str = "=", value: Any = None, boolean: str = "and") -> "QueryBuilder":
        """Add a having clause."""
        if value is None:
            value = operator
            operator = "="

        having = {
            "type": "basic",
            "column": column,
            "operator": operator,
            "value": value,
            "bool": boolean,
        }
        self._havings.append(having)
        return self

    def or_having(self, column: str, operator: str = "=", value: Any = None) -> "QueryBuilder":
        """Add an OR having clause."""
        return self.having(column, operator, value, "or")

    def having_raw(self, sql: str, bindings: List[Any] = None, boolean: str = "and") -> "QueryBuilder":
        """Add a raw having clause."""
        having = {
            "type": "raw",
            "sql": sql,
            "bindings": bindings or [],
            "bool": boolean,
        }
        self._havings.append(having)
        return self

    def or_having_raw(self, sql: str, bindings: List[Any] = None) -> "QueryBuilder":
        """Add a raw OR having clause."""
        return self.having_raw(sql, bindings, "or")

    def having_between(self, column: str, values: List[Any], boolean: str = "and", not_: bool = False) -> "QueryBuilder":
        """Add a having between clause."""
        having = {
            "type": "between",
            "column": column,
            "values": values,
            "bool": boolean,
            "not": not_,
        }
        self._havings.append(having)
        return self

    # =========================================================================
    # Order By
    # =========================================================================

    def order_by(self, column: str, direction: str = "asc") -> "QueryBuilder":
        """Add an order by clause."""
        self._orders.append((column, direction.lower()))
        return self

    def order_by_desc(self, column: str) -> "QueryBuilder":
        """Add an order by desc clause."""
        return self.order_by(column, "desc")

    def order_by_raw(self, sql: str, bindings: List[Any] = None) -> "QueryBuilder":
        """Add a raw order by clause."""
        self._orders.append((sql, ""))
        if bindings:
            self._bindings["order"].extend(bindings)
        return self

    def reorder(self, *columns: str) -> "QueryBuilder":
        """Remove all existing orders and add new ones."""
        self._orders = []
        self._bindings["order"] = []
        for col in columns:
            if " " in col:
                c, d = col.rsplit(" ", 1)
                self.order_by(c, d)
            else:
                self.order_by(col)
        return self

    def latest(self, column: str = "created_at") -> "QueryBuilder":
        """Order by column descending."""
        return self.order_by(column, "desc")

    def oldest(self, column: str = "created_at") -> "QueryBuilder":
        """Order by column ascending."""
        return self.order_by(column, "asc")

    def in_random_order(self, seed: Optional[int] = None) -> "QueryBuilder":
        """Order by random."""
        if seed is not None:
            return self.order_by_raw(f"RAND({seed})")
        return self.order_by_raw("RAND()")

    # =========================================================================
    # Limit / Offset
    # =========================================================================

    def limit(self, value: int) -> "QueryBuilder":
        """Set the limit."""
        self._limit = value
        return self

    def offset(self, value: int) -> "QueryBuilder":
        """Set the offset."""
        self._offset = value
        return self

    def skip(self, value: int) -> "QueryBuilder":
        """Alias for offset."""
        return self.offset(value)

    def take(self, value: int) -> "QueryBuilder":
        """Alias for limit."""
        return self.limit(value)

    def for_page(self, page: int, per_page: int = 15) -> "QueryBuilder":
        """Set limit and offset for pagination."""
        self._page = page
        self._paginate = per_page
        return self.limit(per_page).offset((page - 1) * per_page)

    # =========================================================================
    # Unions
    # =========================================================================

    def union(self, query: Union["QueryBuilder", Callable], all: bool = False) -> "QueryBuilder":
        """Add a union clause."""
        if callable(query):
            q = self.__class__(self.connection)
            query(q)
            query = q

        self._unions.append({"query": query, "all": all})
        return self

    def union_all(self, query: Union["QueryBuilder", Callable]) -> "QueryBuilder":
        """Add a union all clause."""
        return self.union(query, all=True)

    # =========================================================================
    # Locking
    # =========================================================================

    def lock_for_update(self) -> "QueryBuilder":
        """Lock the selected rows for update."""
        self._for_update = True
        return self

    def shared_lock(self) -> "QueryBuilder":
        """Lock the selected rows with a shared lock."""
        self._shared_lock = True
        return self

    # =========================================================================
    # Aggregates
    # =========================================================================

    def count(self, columns: Union[str, Expression] = "*") -> int:
        """Get the count of matching records."""
        return self._aggregate("COUNT", columns)

    def min(self, column: str) -> Any:
        """Get the minimum value of a column."""
        return self._aggregate("MIN", column)

    def max(self, column: str) -> Any:
        """Get the maximum value of a column."""
        return self._aggregate("MAX", column)

    def sum(self, column: str) -> Any:
        """Get the sum of a column."""
        return self._aggregate("SUM", column)

    def avg(self, column: str) -> Any:
        """Get the average value of a column."""
        return self._aggregate("AVG", column)

    def _aggregate(self, function: str, columns: Union[str, Expression] = "*") -> Any:
        """Execute an aggregate function."""
        original_columns = self._columns
        original_bindings = copy.deepcopy(self._bindings)

        if isinstance(columns, Expression):
            col_str = str(columns)
        else:
            col_str = columns

        self._columns = [f"{function}({col_str}) AS aggregate"]
        self._aggregate_function = function

        result = self.first()

        # Restore
        self._columns = original_columns
        self._bindings = original_bindings
        self._aggregate_function = None

        if result:
            return result.get("aggregate")
        return None

    # =========================================================================
    # Get Results
    # =========================================================================

    def get(self, columns: Union[str, List[str]] = "*") -> List[Dict[str, Any]]:
        """Execute the query and get all results."""
        if isinstance(columns, str):
            columns = [columns]

        original_columns = self._columns
        self._columns = columns if columns != ["*"] else None

        results = self._run_select()

        self._columns = original_columns
        return results

    def first(self, columns: Union[str, List[str]] = "*") -> Optional[Dict[str, Any]]:
        """Execute the query and get the first result."""
        results = self.take(1).get(columns)
        return results[0] if results else None

    def first_or_fail(self, columns: Union[str, List[str]] = "*") -> Dict[str, Any]:
        """Execute the query and get the first result or raise exception."""
        result = self.first(columns)
        if result is None:
            from laravelpy_core.exceptions import NotFoundHttpException
            raise NotFoundHttpException("No query results for model.")
        return result

    def find(self, id: Any, columns: Union[str, List[str]] = "*") -> Optional[Dict[str, Any]]:
        """Find a record by primary key."""
        return self.where("id", id).first(columns)

    def find_or_fail(self, id: Any, columns: Union[str, List[str]] = "*") -> Dict[str, Any]:
        """Find a record by primary key or raise exception."""
        result = self.find(id, columns)
        if result is None:
            from laravelpy_core.exceptions import NotFoundHttpException
            raise NotFoundHttpException("No query results for model.")
        return result

    def exists(self) -> bool:
        """Check if any records exist."""
        return self.count() > 0

    def doesnt_exist(self) -> bool:
        """Check if no records exist."""
        return not self.exists()

    def _run_select(self) -> List[Dict[str, Any]]:
        """Run the query as a select."""
        sql = self.to_sql()
        bindings = self.get_bindings()
        return self.connection.select(sql, bindings.get("select", []) + bindings.get("where", []) + bindings.get("order", []))

    # =========================================================================
    # Insert / Update / Delete
    # =========================================================================

    def insert(self, values: List[Dict[str, Any]]) -> bool:
        """Insert records."""
        if not values:
            return True

        # Get columns from first record
        columns = list(values[0].keys())
        bindings = []

        for record in values:
            for col in columns:
                bindings.append(record.get(col))

        sql = self.grammar.compile_insert(self, columns, values)
        self.connection.insert(sql, bindings)
        return True

    def insert_get_id(self, values: Dict[str, Any], sequence: Optional[str] = None) -> int:
        """Insert a record and return the ID."""
        columns = list(values.keys())
        bindings = list(values.values())

        sql = self.grammar.compile_insert(self, columns, [values])
        return self.connection.insert(sql, bindings)

    def update(self, values: Dict[str, Any]) -> int:
        """Update records."""
        bindings = list(values.values())
        sql = self.grammar.compile_update(self, values)
        return self.connection.update(sql, bindings)

    def update_or_insert(self, attributes: Dict[str, Any], values: Dict[str, Any]) -> bool:
        """Update or insert a record."""
        if self.where(attributes).exists():
            return self.where(attributes).update(values) > 0
        else:
            merged = {**attributes, **values}
            self.insert([merged])
            return True

    def increment(self, column: str, amount: int = 1, extra: Dict[str, Any] = None) -> int:
        """Increment a column value."""
        extra = extra or {}
        values = {column: self.connection.raw(f"{self.grammar.wrap(column)} + {amount}")}
        values.update(extra)
        return self.update(values)

    def decrement(self, column: str, amount: int = 1, extra: Dict[str, Any] = None) -> int:
        """Decrement a column value."""
        extra = extra or {}
        values = {column: self.connection.raw(f"{self.grammar.wrap(column)} - {amount}")}
        values.update(extra)
        return self.update(values)

    def delete(self) -> int:
        """Delete records."""
        sql = self.grammar.compile_delete(self)
        bindings = self.get_bindings().get("where", [])
        return self.connection.delete(sql, bindings)

    def truncate(self) -> None:
        """Truncate the table."""
        table = self._from
        if table:
            self.connection.unprepared(f"TRUNCATE TABLE {table}")

    # =========================================================================
    # Chunking / Lazy
    # =========================================================================

    def chunk(self, count: int, callback: Callable[[List[Dict[str, Any]]], bool]) -> bool:
        """Chunk the results."""
        page = 1
        while True:
            results = self.for_page(page, count).get()
            if not results:
                break

            if callback(results) is False:
                return False

            if len(results) < count:
                break

            page += 1

        return True

    def chunk_by_id(self, count: int, callback: Callable[[List[Dict[str, Any]]], bool], column: str = "id", alias: str = "id") -> bool:
        """Chunk by ID for better performance on large tables."""
        last_id = 0
        while True:
            results = self.where(column, ">", last_id).order_by(column).take(count).get()
            if not results:
                break

            if callback(results) is False:
                return False

            last_id = results[-1][alias]
            if len(results) < count:
                break

        return True

    def lazy(self, columns: Union[str, List[str]] = "*") -> Iterable[Dict[str, Any]]:
        """Lazily iterate over results."""
        if isinstance(columns, str):
            columns = [columns]

        original_columns = self._columns
        self._columns = columns if columns != ["*"] else None

        sql = self.to_sql()
        bindings = self.get_bindings()

        cursor = self.connection.cursor(sql, bindings.get("select", []) + bindings.get("where", []) + bindings.get("order", []))

        for row in cursor:
            yield dict(row._mapping)

        self._columns = original_columns

    def cursor(self) -> Iterable[Dict[str, Any]]:
        """Alias for lazy."""
        return self.lazy()

    # =========================================================================
    # Pagination
    # =========================================================================

    def paginate(self, per_page: int = 15, page: Optional[int] = None, page_name: str = "page") -> "PaginationResult":
        """Paginate the query results."""
        from .pagination import PaginationResult

        page = page or 1
        self._paginate = per_page
        self._page = page
        self._page_name = page_name

        # Get total count
        total = self._get_count_for_pagination()

        # Get results for current page
        self.for_page(page, per_page)
        results = self.get()

        return PaginationResult(
            items=results,
            total=total,
            per_page=per_page,
            current_page=page,
            page_name=page_name,
        )

    def simple_paginate(self, per_page: int = 15, page: Optional[int] = None, page_name: str = "page") -> "SimplePaginationResult":
        """Simple pagination (only next/previous)."""
        from .pagination import SimplePaginationResult

        page = page or 1
        self._paginate = per_page
        self._page = page
        self._page_name = page_name

        # Get one extra to check if there's a next page
        self.for_page(page, per_page + 1)
        results = self.get()

        has_more = len(results) > per_page
        if has_more:
            results = results[:per_page]

        return SimplePaginationResult(
            items=results,
            per_page=per_page,
            current_page=page,
            page_name=page_name,
            has_more=has_more,
        )

    def _get_count_for_pagination(self) -> int:
        """Get count for pagination without orders/limits."""
        # Clone query without orders, limits, offsets
        clone = self._clone_for_count()
        return clone.count()

    def _clone_for_count(self) -> "QueryBuilder":
        """Clone query for counting."""
        clone = self.__class__(self.connection)
        clone._from = self._from
        clone._joins = copy.deepcopy(self._joins)
        clone._wheres = copy.deepcopy(self._wheres)
        clone._groups = copy.deepcopy(self._groups)
        clone._havings = copy.deepcopy(self._havings)
        clone._bindings = copy.deepcopy(self._bindings)
        clone.grammar = self.grammar
        return clone

    # =========================================================================
    # SQL Compilation
    # =========================================================================

    def to_sql(self) -> str:
        """Compile the query to SQL."""
        if self._aggregate:
            return self.grammar.compile_select(self)
        return self.grammar.compile_select(self)

    def get_bindings(self) -> Dict[str, List[Any]]:
        """Get all query bindings."""
        bindings = copy.deepcopy(self._bindings)

        # Add join bindings
        for join in self._joins:
            # In a full implementation, joins might have bindings
            pass

        return bindings

    def get_raw_bindings(self) -> List[Any]:
        """Get all bindings as a flat list."""
        bindings = []
        for key in ["select", "from", "join", "where", "having", "order", "union"]:
            bindings.extend(self._bindings.get(key, []))
        return bindings

    # =========================================================================
    # Utility
    # =========================================================================

    def clone(self) -> "QueryBuilder":
        """Clone the query builder."""
        clone = self.__class__(self.connection)
        clone._columns = copy.deepcopy(self._columns)
        clone._distinct = self._distinct
        clone._from = self._from
        clone._joins = copy.deepcopy(self._joins)
        clone._wheres = copy.deepcopy(self._wheres)
        clone._groups = copy.deepcopy(self._groups)
        clone._havings = copy.deepcopy(self._havings)
        clone._orders = copy.deepcopy(self._orders)
        clone._limit = self._limit
        clone._offset = self._offset
        clone._unions = copy.deepcopy(self._unions)
        clone._union_limit = self._union_limit
        clone._union_offset = self._union_offset
        clone._union_orders = copy.deepcopy(self._union_orders)
        clone._bindings = copy.deepcopy(self._bindings)
        clone._lock = self._lock
        clone._for_update = self._for_update
        clone._shared_lock = self._shared_lock
        clone._aggregate = self._aggregate
        clone._paginate = self._paginate
        clone._page = self._page
        clone._page_name = self._page_name
        clone.grammar = self.grammar
        return clone

    def __copy__(self) -> "QueryBuilder":
        return self.clone()

    def __deepcopy__(self, memo) -> "QueryBuilder":
        return self.clone()


# Convenience function
def table(table: str, connection: Optional[Connection] = None) -> QueryBuilder:
    """Create a query builder for a table."""
    if connection is None:
        # Get default connection from app
        from laravelpy_core import Application
        app = Application()
        connection = app.make("db").connection()

    return connection.table(table)