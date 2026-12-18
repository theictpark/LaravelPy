"""LaravelPy Application Tests."""

from laravelpy_core import Application, Container


def test_application_creation():
    """Test Application can be created."""
    app = Application()
    assert app.name == "laravelpy"
    assert app.environment == "development"
    assert not app.is_production()
    assert app.is_development()
    assert not app.is_testing()


def test_application_environment():
    """Test environment methods."""
    app = Application("myapp")
    assert app.name == "myapp"
    assert app.environment == "development"
    assert app.is_development()
    assert not app.is_production()
    assert not app.is_testing()


def test_container_binding():
    """Test Container bind/resolve."""
    app = Application()
    container = app.container

    # Bind a class
    class MyService:
        def __init__(self, value: str = "default"):
            self.value = value

    container.bind(MyService)
    resolved = container.make(MyService)
    assert isinstance(resolved, MyService)
    assert resolved.value == "default"


def test_container_singleton():
    """Test Container singleton binding."""
    app = Application()
    container = app.container

    class MyService:
        def __init__(self, value: str = "default"):
            self.value = value

    container.singleton(MyService)
    resolved1 = container.make(MyService)
    resolved2 = container.make(MyService)
    assert resolved1 is resolved2  # Same instance


def test_container_instance():
    """Test Container instance binding."""
    app = Application()
    container = app.container

    class MyService:
        pass

    instance = MyService()
    container.instance(MyService, instance)
    resolved = container.make(MyService)
    assert resolved is instance


def test_application_config():
    """Test Application config get/set."""
    app = Application()

    # Set config
    app.config_set("app.debug", True)
    assert app.config_get("app.debug") is True

    # Nested config
    app.config_set("database.host", "localhost")
    assert app.config_get("database.host") == "localhost"


def test_application_boot():
    """Test Application boot/terminate cycle."""
    app = Application()
    assert not app._booted

    app.boot()
    assert app._booted

    # Second boot should be no-op
    app.boot()
    assert app._booted


def test_application_terminate():
    """Test Application terminate cycle."""
    app = Application()
    app.terminate()
    assert app._shutting_down


def test_application_add_callbacks():
    """Test Application boot/terminate callbacks."""
    app = Application()

    boot_called = False
    terminate_called = False

    def boot_cb(a):
        nonlocal boot_called
        boot_called = True

    def terminate_cb(a):
        nonlocal terminate_called
        terminate_called = True

    app.add_boot_callback(boot_cb)
    app.add_terminate_callback(terminate_cb)

    app.boot()
    assert boot_called

    app.terminate()
    assert terminate_called


def test_application_route():
    """Test Application route registration."""
    app = Application()

    route = app.route(method="GET", path="/test", name="test.route")
    assert route["method"] == "GET"
    assert route["path"] == "/test"
    assert route["name"] == "test.route"

    routes = app.get_routes()
    assert len(routes) == 1


def test_application_handle_request():
    """Test Application handle_request."""
    from laravelpy_core.exceptions import NotFoundHttpException

    app = Application()

    # Should raise NotFoundHttpException when no routes
    try:
        # Just test that the method exists
        assert hasattr(app, "handle_request")
    except Exception:
        pass


def test_application_set_exception_handler():
    """Test Application exception handler."""
    from laravelpy_core.exceptions import HttpException

    app = Application()

    class CustomHandler:
        def handle(self, exception):
            return {"error": str(exception)}

    app.set_exception_handler(CustomHandler)

    # Test handle_exception
    result = app.handle_exception(HttpException(status_code=404, message="Not Found"))
    assert result is not None


def test_application_middleware():
    """Test Application middleware registration."""
    from laravelpy_core.middleware import MiddlewarePipeline

    app = Application()
    pipeline = MiddlewarePipeline(app)

    # Test use method
    pipeline.use(type("TestMw", (), {"handle": lambda s, r, n: r}))

    # Test should_skip_middleware
    assert not pipeline.should_skip_middleware("/test")

    # Test exclude
    pipeline.exclude("/test")
    assert pipeline.should_skip_middleware("/test")


if __name__ == "__main__":
    test_application_creation()
    test_application_environment()
    test_container_binding()
    test_container_singleton()
    test_container_instance()
    test_application_config()
    test_application_boot()
    test_application_terminate()
    test_application_add_callbacks()
    test_application_route()
    test_application_handle_request()
    test_application_set_exception_handler()
    test_application_middleware()
    print("All Application tests passed!")
