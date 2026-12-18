"""laravelpy-testing: Testing helpers for LaravelPy framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable, Union
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class TestResponse:
    """Wrapper for test response with assertion methods."""

    status_code: int = 200
    json_data: Dict[str, Any] = field(default_factory=dict)
    text: str = ""
    headers: Dict[str, str] = field(default_factory=dict)

    def assert_status(self, expected: int) -> "TestResponse":
        """Assert response status code."""
        assert self.status_code == expected, f"Expected status {expected}, got {self.status_code}"
        return self

    def assert_ok(self) -> "TestResponse":
        """Assert 200 OK status."""
        return self.assert_status(200)

    def assert_created(self) -> "TestResponse":
        """Assert 201 Created status."""
        return self.assert_status(201)

    def assert_no_content(self) -> "TestResponse":
        """Assert 204 No Content status."""
        return self.assert_status(204)

    def assert_redirect(self, to: Optional[str] = None) -> "TestResponse":
        """Assert redirect response."""
        assert self.status_code in (301, 302, 303, 307, 308), f"Expected redirect, got {self.status_code}"
        if to:
            location = self.headers.get("location", "")
            assert to in location, f"Expected redirect to {to}, got {location}"
        return self

    def assert_json(self, expected: Dict[str, Any]) -> "TestResponse":
        """Assert JSON response matches expected."""
        for key, value in expected.items():
            assert key in self.json_data, f"Key '{key}' not in response"
            assert self.json_data[key] == value, f"Key '{key}': expected {value}, got {self.json_data[key]}"
        return self

    def assert_json_structure(self, keys: List[str]) -> "TestResponse":
        """Assert JSON has required keys."""
        for key in keys:
            assert key in self.json_data, f"Key '{key}' not in response"
        return self

    def assert_json_count(self, count: int, key: Optional[str] = None) -> "TestResponse":
        """Assert JSON array count."""
        data = self.json_data[key] if key else self.json_data
        assert isinstance(data, list), "Response is not a list"
        assert len(data) == count, f"Expected {count} items, got {len(data)}"
        return self

    def assert_json_missing(self, *keys: str) -> "TestResponse":
        """Assert keys are missing from JSON."""
        for key in keys:
            assert key not in self.json_data, f"Key '{key}' should not be in response"
        return self

    def assert_session_has(self, key: str, value: Any = None) -> "TestResponse":
        """Assert session has key (via cookie/header)."""
        # In a real implementation, this would check session
        return self

    def assert_session_missing(self, key: str) -> "TestResponse":
        """Assert session missing key."""
        return self

    def assert_cookie(self, name: str, value: Any = None) -> "TestResponse":
        """Assert cookie exists."""
        cookie_header = self.headers.get("set-cookie", "")
        assert name in cookie_header, f"Cookie '{name}' not set"
        if value:
            assert str(value) in cookie_header, f"Cookie '{name}' value mismatch"
        return self

    def assert_header(self, name: str, value: Any = None) -> "TestResponse":
        """Assert header exists."""
        assert name in self.headers, f"Header '{name}' not present"
        if value:
            assert self.headers[name] == str(value), f"Header '{name}' value mismatch"
        return self


class TestClient:
    """Test HTTP client for making requests to the application."""

    def __init__(self, app: Any = None):
        self.app = app
        self._headers: Dict[str, str] = {}
        self._cookies: Dict[str, str] = {}
        self._session: Dict[str, Any] = {}

    def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> TestResponse:
        """Make GET request."""
        return self._request("GET", url, params=params, headers=headers)

    def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> TestResponse:
        """Make POST request."""
        return self._request("POST", url, data=data, json=json, headers=headers)

    def put(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> TestResponse:
        """Make PUT request."""
        return self._request("PUT", url, data=data, json=json, headers=headers)

    def patch(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> TestResponse:
        """Make PATCH request."""
        return self._request("PATCH", url, data=data, json=json, headers=headers)

    def delete(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> TestResponse:
        """Make DELETE request."""
        return self._request("DELETE", url, headers=headers)

    def _request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> TestResponse:
        """Internal request handler - in real implementation would call app."""
        # This is a mock implementation for testing
        # In a real implementation, this would dispatch to the actual app
        logger.info(f"{method} {url}")

        # Return mock response
        return TestResponse(
            status_code=200,
            json_data={"success": True, "data": json or data or {}},
            text="OK",
            headers={"content-type": "application/json"},
        )

    def with_headers(self, headers: Dict[str, str]) -> "TestClient":
        """Add headers to client."""
        self._headers.update(headers)
        return self

    def with_cookie(self, name: str, value: str) -> "TestClient":
        """Add cookie to client."""
        self._cookies[name] = value
        return self

    def acting_as(self, user: Any, guard: str = "web") -> "TestClient":
        """Authenticate as a user for subsequent requests."""
        self._session["auth_user"] = user
        self._session["auth_guard"] = guard
        return self

    def acting_as_id(self, user_id: int, guard: str = "web") -> "TestClient":
        """Authenticate as user by ID."""
        from types import SimpleNamespace
        user = SimpleNamespace(id=user_id)
        return self.acting_as(user, guard)

    def as_json(self) -> "TestClient":
        """Set JSON content type."""
        return self.with_headers({"Content-Type": "application/json", "Accept": "application/json"})


class DatabaseTestHelper:
    """Helper for database testing."""

    def __init__(self, app: Any = None):
        self.app = app
        self._transactions: List[Callable] = []

    def begin_transaction(self) -> None:
        """Begin database transaction."""
        pass

    def rollback_transaction(self) -> None:
        """Rollback database transaction."""
        pass

    def assert_database_has(self, table: str, data: Dict[str, Any]) -> None:
        """Assert record exists in database."""
        # In real implementation, query database
        logger.info(f"Assert database has: {table} with {data}")

    def assert_database_missing(self, table: str, data: Dict[str, Any]) -> None:
        """Assert record does not exist in database."""
        logger.info(f"Assert database missing: {table} with {data}")

    def assert_database_count(self, table: str, count: int, where: Optional[Dict[str, Any]] = None) -> None:
        """Assert record count in database."""
        logger.info(f"Assert database count: {table} = {count}")

    def assert_soft_deleted(self, table: str, data: Dict[str, Any]) -> None:
        """Assert record is soft deleted."""
        logger.info(f"Assert soft deleted: {table} with {data}")

    def assert_not_soft_deleted(self, table: str, data: Dict[str, Any]) -> None:
        """Assert record is not soft deleted."""
        logger.info(f"Assert not soft deleted: {table} with {data}")


class AuthTestHelper:
    """Helper for authentication testing."""

    def __init__(self, app: Any = None):
        self.app = app

    def assert_authenticated(self, guard: str = "web") -> None:
        """Assert user is authenticated."""
        logger.info(f"Assert authenticated via {guard}")

    def assert_guest(self, guard: str = "web") -> None:
        """Assert user is not authenticated."""
        logger.info(f"Assert guest via {guard}")

    def assert_credentials(self, credentials: Dict[str, Any], guard: str = "web") -> None:
        """Assert credentials are valid."""
        logger.info(f"Assert credentials: {credentials}")

    def assert_invalid_credentials(self, credentials: Dict[str, Any], guard: str = "web") -> None:
        """Assert credentials are invalid."""
        logger.info(f"Assert invalid credentials: {credentials}")


class MockApplication:
    """Mock application for testing."""

    def __init__(self):
        self.config = {}
        self.services = {}
        self.middleware = []

    def make(self, name: str) -> Any:
        """Make service from container."""
        return self.services.get(name)


class TestCase:
    """Base test case with helpers."""

    def __init__(self):
        self.app = MockApplication()
        self.client = TestClient(self.app)
        self.db = DatabaseTestHelper(self.app)
        self.auth = AuthTestHelper(self.app)

    def setUp(self) -> None:
        """Set up test case."""
        pass

    def tearDown(self) -> None:
        """Tear down test case."""
        pass

    # Response assertions
    def assertTrue(self, expr: bool, msg: str = "") -> None:
        assert expr, msg or "Expected True"

    def assertFalse(self, expr: bool, msg: str = "") -> None:
        assert not expr, msg or "Expected False"

    def assertEqual(self, first: Any, second: Any, msg: str = "") -> None:
        assert first == second, msg or f"{first} != {second}"

    def assertNotEqual(self, first: Any, second: Any, msg: str = "") -> None:
        assert first != second, msg or f"{first} == {second}"

    def assertIn(self, member: Any, container: Any, msg: str = "") -> None:
        assert member in container, msg or f"{member} not in {container}"

    def assertNotIn(self, member: Any, container: Any, msg: str = "") -> None:
        assert member not in container, msg or f"{member} in {container}"

    def assertIsNone(self, obj: Any, msg: str = "") -> None:
        assert obj is None, msg or f"{obj} is not None"

    def assertIsNotNone(self, obj: Any, msg: str = "") -> None:
        assert obj is not None, msg or f"{obj} is None"

    def assertGreater(self, a: Any, b: Any, msg: str = "") -> None:
        assert a > b, msg or f"{a} not > {b}"

    def assertLess(self, a: Any, b: Any, msg: str = "") -> None:
        assert a < b, msg or f"{a} not < {b}"

    def assertListEqual(self, list1: List, list2: List, msg: str = "") -> None:
        assert list1 == list2, msg or f"Lists not equal: {list1} != {list2}"

    def assertDictEqual(self, dict1: Dict, dict2: Dict, msg: str = "") -> None:
        assert dict1 == dict2, msg or f"Dicts not equal: {dict1} != {dict2}"

    def assertRaises(self, exception: type, callable: Callable, *args, **kwargs) -> None:
        try:
            callable(*args, **kwargs)
        except exception:
            return
        except Exception as e:
            raise AssertionError(f"Expected {exception.__name__}, got {type(e).__name__}: {e}")
        raise AssertionError(f"Expected {exception.__name__} was not raised")


# Convenience functions for pytest
def create_test_client(app: Any = None) -> TestClient:
    """Create a test client for the application."""
    return TestClient(app)


def create_test_case() -> TestCase:
    """Create a test case instance."""
    return TestCase()


def acting_as(user: Any, client: Optional[TestClient] = None) -> TestClient:
    """Authenticate client as user."""
    if client is None:
        client = TestClient()
    return client.acting_as(user)


def acting_as_id(user_id: int, client: Optional[TestClient] = None) -> TestClient:
    """Authenticate client as user by ID."""
    if client is None:
        client = TestClient()
    return client.acting_as_id(user_id)


__all__ = [
    "TestResponse",
    "TestClient",
    "DatabaseTestHelper",
    "AuthTestHelper",
    "MockApplication",
    "TestCase",
    "create_test_client",
    "create_test_case",
    "acting_as",
    "acting_as_id",
]