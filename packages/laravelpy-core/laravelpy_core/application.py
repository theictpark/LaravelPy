"""LaravelPy Application Core."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set

# Container is always loaded from the sibling container.py module
# This works both when imported as part of the laravelpy-core package
# and when used standalone with the path on sys.path
import importlib.util
import os
import sys

# Get the directory of this file to find container.py
_this_dir = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "laravelpy_container",
    os.path.join(_this_dir, "container.py"),
)
_container_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_container_mod)
Container = _container_mod.Container


class Application:
    """
    The LaravelPy Application class.

    The central hub of the framework. Holds the service container,
    manages the application lifecycle, and provides access to all services.
    """

    def __init__(self, name: str = "laravelpy") -> None:
        self.name = name
        self.environment: str = "development"
        self._booted: bool = False
        self._shutting_down: bool = False

        # Service container
        self.container: Container = Container(self)

        # Configuration
        self.config: Dict[str, Any] = {}

        # Registered service providers
        self._service_providers: List[type] = []
        self._deferred_providers: List[tuple] = []  # (provider_class, min_priority)

        # Boot callbacks
        self._boot_callbacks: List[Callable] = []

        # Termination callbacks
        self._terminate_callbacks: List[Callable] = []

        # Middleware
        self._global_middleware: List[type] = []
        self._termination_middleware: List[type] = []

        # Routes and routing
        self._routes: List[dict] = []

        # Exception handler
        self._exception_handler: Optional[type] = None

    def environment(self) -> str:
        """Return the application environment."""
        return self.environment

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"

    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"

    def is_testing(self) -> bool:
        """Check if running in testing environment."""
        return self.environment == "testing"

    def boot(self) -> None:
        """Boot the application."""
        if self._booted or self._shutting_down:
            return

        # Register deferred providers
        for provider_info in self._deferred_providers:
            provider_class = provider_info[0]
            # Check if provider should be registered based on conditions
            provider_instance = provider_class(self)
            provider_instance.register()
            provider_instance.boot()

        self._booted = True

        # Run boot callbacks
        for callback in self._boot_callbacks:
            try:
                callback(self)
            except Exception:
                pass  # Boot callbacks should not crash the app

    def terminate(self) -> None:
        """Terminate the application."""
        if self._shutting_down:
            return

        self._shutting_down = True

        # Run termination middleware
        for middleware in self._termination_middleware:
            try:
                middleware.terminate(self)
            except Exception:
                pass

        # Run terminate callbacks
        for callback in self._terminate_callbacks:
            try:
                callback(self)
            except Exception:
                pass

    def make(self, cls: type, *args: Any, **kwargs: Any) -> Any:
        """Make (resolve) a class from the container."""
        return self.container.make(cls, *args, **kwargs)

    def resolve(self, cls: type, *args: Any, **kwargs: Any) -> Any:
        """Resolve a class from the container."""
        return self.container.resolve(cls, *args, **kwargs)

    def bound(self, name: str) -> bool:
        """Check if a binding exists."""
        return self.container.bound(name)

    def has(self, name: str) -> bool:
        """Check if a binding exists."""
        return self.container.has(name)

    def config_get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        # Support dot notation: "app.debug"
        parts = key.split(".")
        value: Any = self.config
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return default
        return value

    def config_set(self, key: str, value: Any) -> None:
        """Set a configuration value."""
        parts = key.split(".")
        d: Dict[str, Any] = self.config
        for part in parts[:-1]:
            if part not in d:
                d[part] = {}
            d = d[part]
        d[parts[-1]] = value

    def register_provider(self, provider_class: type, deferred: bool = False) -> None:
        """Register a service provider."""
        if deferred:
            self._deferred_providers.append((provider_class, 0))
        else:
            self._service_providers.append(provider_class)

    def add_boot_callback(self, callback: Callable[[], None]) -> None:
        """Add a boot callback."""
        self._boot_callbacks.append(callback)

    def add_terminate_callback(self, callback: Callable[[], None]) -> None:
        """Add a termination callback."""
        self._terminate_callbacks.append(callback)

    def use(self, middleware: type) -> None:
        """Add global middleware."""
        self._global_middleware.append(middleware)

    def termination_use(self, middleware: type) -> None:
        """Add termination middleware."""
        self._termination_middleware.append(middleware)

    def route(self, **kwargs: Any) -> dict:
        """Define a route."""
        route: dict = {
            "method": kwargs.get("method"),
            "path": kwargs.get("path"),
            "middleware": kwargs.get("middleware", []),
            "action": kwargs.get("action"),
            "uses": kwargs.get("uses"),
            "name": kwargs.get("name"),
        }
        self._routes.append(route)
        return route

    def handle_request(self, request: Any) -> Any:
        """Handle an incoming HTTP request."""
        if not self._booted:
            self.boot()

        # Run global middleware
        for middleware in self._global_middleware:
            try:
                middleware.handle(request, self._next_middleware)
            except Exception:
                pass

        # Match route
        route = self._match_route(request)

        if route is None:
            from .exceptions import NotFoundHttpException
            raise NotFoundHttpException(f"No route found for {request.method} {request.path}")

        # Execute route middleware
        # ...

        # Execute controller
        # ...

        return None

    def _match_route(self, request: Any) -> Optional[dict]:
        """Match a route for the given request."""
        for route in self._routes:
            # Simple route matching - check method and path
            if (route.get("method") == request.method or route.get("method") == "*") and \
               self._path_matches(route.get("path", ""), request.path):
                return route
        return None

    def _path_matches(self, route_path: str, request_path: str) -> bool:
        """Check if request_path matches route_path."""
        # Exact match
        if route_path == request_path:
            return True

        # Handle parameterized routes like /posts/{id}
        if "{" in route_path and "}" in route_path:
            import re
            pattern = self._convert_to_pattern(route_path)
            return bool(re.match(f"^{pattern}$", request_path))

        return False

    def _convert_to_pattern(self, path: str) -> str:
        """Convert a route path to a regex pattern."""
        import re
        result = ""
        i = 0
        while i < len(path):
            if path[i] == '{':
                j = path.index('}', i)
                param = path[i + 1:j]
                if param.endswith('?'):
                    param_name = param[:-1]
                    result += r'(?P<' + param_name + r'>[^/]+)?'
                else:
                    result += r'(?P<' + param + r'>[^/]+)'
                i = j + 1
            elif path[i] == '/':
                result += r'\/'
                i += 1
            else:
                if path[i] in r'.^$+{}[]|\\':
                    result += r'\\' + path[i]
                else:
                    result += path[i]
                i += 1
        return result

    def set_exception_handler(self, handler_class: type) -> None:
        """Set the exception handler class."""
        self._exception_handler = handler_class

    def handle_exception(self, exception: Exception) -> Any:
        """Handle an exception and return a response."""
        if self._exception_handler:
            handler = self._exception_handler()
            return handler.handle(exception)

        # Default error response
        from .responses import JsonResponse
        from .exceptions import NotFoundHttpException

        status = 500
        if isinstance(exception, NotFoundHttpException):
            status = 404

        return JsonResponse(
            {"error": str(exception)},
            status=status
        )

    def get_routes(self) -> List[dict]:
        """Get all registered routes."""
        return self._routes