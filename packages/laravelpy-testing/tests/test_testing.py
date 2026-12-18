"""Tests for laravelpy-testing package."""

from laravelpy_testing import (
    TestResponse,
    TestClient,
    DatabaseTestHelper,
    AuthTestHelper,
    MockApplication,
    TestCase,
    create_test_client,
    create_test_case,
    acting_as,
    acting_as_id,
)


def test_test_response_assertions():
    """Test TestResponse assertion methods."""
    resp = TestResponse(status_code=200, json_data={"name": "John", "age": 30})

    # Test status assertions
    resp.assert_ok()
    resp.assert_status(200)

    # Test JSON assertions
    resp.assert_json({"name": "John"})
    resp.assert_json_structure(["name", "age"])
    resp.assert_json_missing("email")

    # Test JSON count
    resp2 = TestResponse(status_code=200, json_data=[{"id": 1}, {"id": 2}])
    resp2.assert_json_count(2)


def test_test_response_created():
    """Test created response assertion."""
    resp = TestResponse(status_code=201)
    resp.assert_created()


def test_test_response_no_content():
    """Test no content response assertion."""
    resp = TestResponse(status_code=204)
    resp.assert_no_content()


def test_test_response_redirect():
    """Test redirect response assertion."""
    resp = TestResponse(status_code=302, headers={"location": "/login"})
    resp.assert_redirect()
    resp.assert_redirect(to="/login")


def test_test_client_methods():
    """Test TestClient HTTP methods."""
    client = TestClient()

    # Test all methods return TestResponse
    resp = client.get("/test")
    assert isinstance(resp, TestResponse)
    assert resp.status_code == 200

    resp = client.post("/test", json={"data": "value"})
    assert isinstance(resp, TestResponse)

    resp = client.put("/test", json={"data": "value"})
    assert isinstance(resp, TestResponse)

    resp = client.patch("/test", json={"data": "value"})
    assert isinstance(resp, TestResponse)

    resp = client.delete("/test")
    assert isinstance(resp, TestResponse)


def test_test_client_headers():
    """Test TestClient header management."""
    client = TestClient()
    client.with_headers({"Authorization": "Bearer token"})
    assert client._headers["Authorization"] == "Bearer token"

    client.with_cookie("session", "abc123")
    assert client._cookies["session"] == "abc123"


def test_test_client_authentication():
    """Test TestClient authentication helpers."""
    client = TestClient()

    # Test acting_as
    user = type('User', (), {'id': 1, 'name': 'Test'})()
    client.acting_as(user)
    assert client._session["auth_user"] == user
    assert client._session["auth_guard"] == "web"

    # Test acting_as_id
    client2 = TestClient()
    client2.acting_as_id(42)
    assert client2._session["auth_user"].id == 42


def test_database_helper():
    """Test DatabaseTestHelper methods."""
    helper = DatabaseTestHelper()

    # These just log in mock implementation
    helper.assert_database_has("users", {"email": "test@test.com"})
    helper.assert_database_missing("users", {"email": "missing@test.com"})
    helper.assert_database_count("users", 5)
    helper.assert_soft_deleted("users", {"id": 1})
    helper.assert_not_soft_deleted("users", {"id": 2})


def test_auth_helper():
    """Test AuthTestHelper methods."""
    helper = AuthTestHelper()

    helper.assert_authenticated()
    helper.assert_guest()
    helper.assert_credentials({"email": "test@test.com", "password": "secret"})
    helper.assert_invalid_credentials({"email": "test@test.com", "password": "wrong"})


def test_mock_application():
    """Test MockApplication."""
    app = MockApplication()
    app.services["test"] = "value"
    assert app.make("test") == "value"
    assert app.make("missing") is None


def test_test_case():
    """Test TestCase base class."""
    case = TestCase()

    # Test built-in assertions
    case.assertTrue(True)
    case.assertFalse(False)
    case.assertEqual(1, 1)
    case.assertNotEqual(1, 2)
    case.assertIn("a", ["a", "b", "c"])
    case.assertNotIn("d", ["a", "b", "c"])
    case.assertIsNone(None)
    case.assertIsNotNone("value")
    case.assertGreater(5, 3)
    case.assertLess(3, 5)
    case.assertListEqual([1, 2], [1, 2])
    case.assertDictEqual({"a": 1}, {"a": 1})

    # Test assertRaises
    case.assertRaises(ValueError, lambda: int("abc"))

    # Test helpers
    assert isinstance(case.client, TestClient)
    assert isinstance(case.db, DatabaseTestHelper)
    assert isinstance(case.auth, AuthTestHelper)


def test_convenience_functions():
    """Test convenience functions."""
    client = create_test_client()
    assert isinstance(client, TestClient)

    case = create_test_case()
    assert isinstance(case, TestCase)

    client2 = acting_as(type('User', (), {'id': 1})())
    assert isinstance(client2, TestClient)
    assert client2._session["auth_user"].id == 1

    client3 = acting_as_id(99)
    assert isinstance(client3, TestClient)
    assert client3._session["auth_user"].id == 99


if __name__ == "__main__":
    test_test_response_assertions()
    test_test_response_created()
    test_test_response_no_content()
    test_test_response_redirect()
    test_test_client_methods()
    test_test_client_headers()
    test_test_client_authentication()
    test_database_helper()
    test_auth_helper()
    test_mock_application()
    test_test_case()
    test_convenience_functions()
    print("All testing tests passed!")