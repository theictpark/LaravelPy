"""Tests for laravelpy-inertia package."""

from laravelpy_inertia import (
    InertiaResponse,
    InertiaMiddleware,
    SharedPropsManager,
    Inertia,
    InertiaRequest,
    FlashManager,
    AssetVersion,
    InertiaServiceProvider,
    create_inertia_service,
    inertia_render,
    inertia_redirect,
)


def test_inertia_response_serialization():
    """Test InertiaResponse JSON serialization."""
    resp = InertiaResponse(
        component="Dashboard",
        props={"user": {"name": "John"}},
        url="/dashboard",
        version="1.0.0",
    )
    json_data = resp.to_json()
    assert '"component": "Dashboard"' in json_data
    assert '"url": "/dashboard"' in json_data
    assert '"version": "1.0.0"' in json_data


def test_inertia_request_headers():
    """Test InertiaRequest header parsing via middleware."""
    req = InertiaRequest(
        headers={"X-Inertia": "true", "X-Inertia-Partial-Data": "name,email"},
        url="/profile",
    )
    middleware = InertiaMiddleware()
    middleware.process_request(req)

    assert req.is_inertia() is True
    assert req.is_partial() is True
    assert req.inertia_partial_data == ["name", "email"]


def test_shared_props_manager():
    """Test SharedPropsManager sharing and lazy resolution."""
    manager = SharedPropsManager()
    manager.share("appName", "LaravelPy")
    manager.lazy("currentUser", lambda: {"id": 1, "name": "Admin"})

    shared = manager.get_shared()
    assert shared["appName"] == "LaravelPy"
    assert shared["currentUser"] == {"id": 1, "name": "Admin"}

    # Test forget
    manager.forget("appName")
    assert manager.has_shared("appName") is False


def test_flash_manager():
    """Test FlashManager for temporary flash messages."""
    flash = FlashManager()
    flash.flash("success", "Saved successfully!")

    assert flash.get("success") == "Saved successfully!"
    # Should be removed after get
    assert flash.get("success") is None


def test_asset_version():
    """Test AssetVersion cache busting resolver."""
    av = AssetVersion(version="1.0")
    assert av() == "1.0"

    av.resolve_with(lambda: "v2.0")
    assert av() == "v2.0"


def test_inertia_renderer():
    """Test Inertia rendering helper."""
    req = InertiaRequest(headers={"X-Inertia": "true"}, url="/test")
    shared = SharedPropsManager().share("env", "testing")

    inertia = Inertia(request=req, shared_props=shared)
    resp = inertia.render("Welcome", {"foo": "bar"})

    assert resp.component == "Welcome"
    assert resp.props["env"] == "testing"
    assert resp.props["foo"] == "bar"


def test_inertia_redirect():
    """Test Inertia redirect helpers."""
    resp = inertia_redirect("/login")
    assert resp.url == "/login"
    assert resp.component == ""


def test_inertia_service_provider():
    """Test InertiaServiceProvider setup."""
    provider = create_inertia_service(version="1.0.0")
    assert provider.asset_version() == "1.0.0"
    assert provider.shared_props is not None


if __name__ == "__main__":
    test_inertia_response_serialization()
    test_inertia_request_headers()
    test_shared_props_manager()
    test_flash_manager()
    test_asset_version()
    test_inertia_renderer()
    test_inertia_redirect()
    test_inertia_service_provider()
    print("All Inertia tests passed successfully!")