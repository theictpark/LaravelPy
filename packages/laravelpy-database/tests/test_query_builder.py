"""Tests for LaravelPy Query Builder."""

import pytest
from unittest.mock import Mock, MagicMock

from laravelpy_database import QueryBuilder, Expression, Grammar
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
        # Return mock results for simple queries
        if "users" in sql and "where" in sql.lower():
            return [{"id": 1, "name": "John", "email": "john@example.com"}]
        elif "count" in sql.lower() or "aggregate" in sql.lower():
            return [{"aggregate": 1}]
        return []

    def insert(self, sql, bindings):
        return 1  # Return inserted ID

    def update(self, sql, bindings):
        return 1  # Return affected rows

    def delete(self, sql, bindings):
        return 1  # Return affected rows

    def cursor(self, sql, bindings):
        return []

    def unprepared(self, sql):
        pass

    def raw(self, sql):
        return Expression(sql)


class TestQueryBuilder:
    """Test QueryBuilder basic functionality."""

    def setup_method(self):
        """Setup for each test."""
        self.connection = MockConnection()
        self.query = QueryBuilder(self.connection, "users")

    def test_select_columns(self):
        """Test selecting columns."""
        self.query.select("id", "name", "email")
        assert self.query._columns == ["id", "name", "email"]

    def test_select_expressions(self):
        """Test selecting raw expressions."""
        self.query.select(Expression("COUNT(*) as count"))
        assert "COUNT(*) as count" in self.query._columns

    def test_add_select(self):
        """Test adding columns to select."""
        self.query.select("id")
        self.query.add_select("name")
        assert self.query._columns == ["id", "name"]

    def test_distinct(self):
        """Test distinct flag."""
        self.query.distinct()
        assert self.query._distinct is True

    def test_from_table(self):
        """Test setting from table."""
        self.query.from_("users")
        assert "users" in self.query._from

    def test_from_subquery(self):
        """Test from subquery."""
        sub = QueryBuilder(self.connection).select("id").from_("users")
        self.query.from_(sub)
        assert "(" in self.query._from and ")" in self.query._from

    def test_join(self):
        """Test inner join."""
        self.query.join("posts", "users.id", "=", "posts.user_id")
        assert len(self.query._joins) == 1
        assert self.query._joins[0]["type"] == "inner"

    def test_left_join(self):
        """Test left join."""
        self.query.left_join("posts", "users.id", "=", "posts.user_id")
        assert len(self.query._joins) == 1
        assert self.query._joins[0]["type"] == "left"

    def test_right_join(self):
        """Test right join."""
        self.query.right_join("posts", "users.id", "=", "posts.user_id")
        assert len(self.query._joins) == 1
        assert self.query._joins[0]["type"] == "right"

    def test_cross_join(self):
        """Test cross join."""
        self.query.cross_join("posts")
        assert len(self.query._joins) == 1
        assert self.query._joins[0]["type"] == "cross"

    def test_where_basic(self):
        """Test basic where clause."""
        self.query.where("age", ">", 18)
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["column"] == "age"
        assert self.query._wheres[0]["operator"] == ">"
        assert self.query._wheres[0]["value"] == 18

    def test_where_with_value_only(self):
        """Test where with column and value (default = operator)."""
        self.query.where("name", "John")
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["operator"] == "="
        assert self.query._wheres[0]["value"] == "John"

    def test_or_where(self):
        """Test or where clause."""
        self.query.where("age", ">", 18).or_where("role", "admin")
        assert len(self.query._wheres) == 2
        assert self.query._wheres[1]["bool"] == "or"

    def test_where_in(self):
        """Test where in clause."""
        self.query.where_in("id", [1, 2, 3])
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["type"] == "in"
        assert self.query._wheres[0]["values"] == [1, 2, 3]

    def test_where_not_in(self):
        """Test where not in clause."""
        self.query.where_not_in("id", [1, 2, 3])
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["not"] is True

    def test_where_null(self):
        """Test where null clause."""
        self.query.where_null("deleted_at")
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["type"] == "null"

    def test_where_between(self):
        """Test where between clause."""
        self.query.where_between("age", [18, 65])
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["type"] == "between"
        assert self.query._wheres[0]["values"] == [18, 65]

    def test_where_exists(self):
        """Test where exists clause."""
        sub = QueryBuilder(self.connection).select("id").from_("posts")
        self.query.where_exists(sub)
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["type"] == "exists"

    def test_where_raw(self):
        """Test raw where clause."""
        self.query.where_raw("age > ?", [18])
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["type"] == "raw"
        assert self.query._wheres[0]["sql"] == "age > ?"

    def test_where_nested(self):
        """Test nested where clause."""
        def scope(q):
            q.where("age", ">", 18).where("active", True)

        self.query.where_nested(scope)
        assert len(self.query._wheres) == 1
        assert self.query._wheres[0]["type"] == "nested"

    def test_group_by(self):
        """Test group by."""
        self.query.group_by("role", "status")
        assert self.query._groups == ["role", "status"]

    def test_having(self):
        """Test having clause."""
        self.query.having("count", ">", 5)
        assert len(self.query._havings) == 1
        assert self.query._havings[0]["column"] == "count"

    def test_order_by(self):
        """Test order by."""
        self.query.order_by("name", "asc")
        assert self.query._orders == [("name", "asc")]

    def test_order_by_desc(self):
        """Test order by desc."""
        self.query.order_by_desc("created_at")
        assert self.query._orders == [("created_at", "desc")]

    def test_limit_offset(self):
        """Test limit and offset."""
        self.query.limit(10).offset(20)
        assert self.query._limit == 10
        assert self.query._offset == 20

    def test_skip_take(self):
        """Test skip and take aliases."""
        self.query.skip(5).take(15)
        assert self.query._offset == 5
        assert self.query._limit == 15

    def test_for_page(self):
        """Test pagination helper."""
        self.query.for_page(2, 15)
        assert self.query._limit == 15
        assert self.query._offset == 15  # (2-1) * 15
        assert self.query._page == 2
        assert self.query._paginate == 15

    def test_union(self):
        """Test union."""
        sub = QueryBuilder(self.connection).select("id").from_("archived_users")
        self.query.union(sub)
        assert len(self.query._unions) == 1
        assert self.query._unions[0]["all"] is False

    def test_union_all(self):
        """Test union all."""
        sub = QueryBuilder(self.connection).select("id").from_("archived_users")
        self.query.union_all(sub)
        assert len(self.query._unions) == 1
        assert self.query._unions[0]["all"] is True

    def test_lock_for_update(self):
        """Test lock for update."""
        self.query.lock_for_update()
        assert self.query._for_update is True

    def test_shared_lock(self):
        """Test shared lock."""
        self.query.shared_lock()
        assert self.query._shared_lock is True

    def test_aggregates(self):
        """Test aggregate functions."""
        # Mock count to return a value
        original_select = self.connection.select
        self.connection.select = Mock(return_value=[{"aggregate": 5}])

        count = self.query.count()
        assert count == 5

        # Restore
        self.connection.select = original_select

    def test_clone(self):
        """Test cloning query builder."""
        self.query.select("id", "name").where("age", ">", 18).order_by("name")
        clone = self.query.clone()

        assert clone._columns == self.query._columns
        assert clone._wheres == self.query._wheres
        assert clone._orders == self.query._orders

    def test_to_sql(self):
        """Test SQL compilation."""
        self.query.select("id", "name").from_("users").where("age", ">", 18)
        sql = self.query.to_sql()
        assert "SELECT" in sql
        assert "users" in sql
        assert "WHERE" in sql
        assert "age" in sql


class TestExpression:
    """Test Expression class."""

    def test_expression_creation(self):
        """Test creating an expression."""
        expr = Expression("NOW()")
        assert str(expr) == "NOW()"

    def test_expression_repr(self):
        """Test expression repr."""
        expr = Expression("NOW()")
        assert repr(expr) == "Expression('NOW()')"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])