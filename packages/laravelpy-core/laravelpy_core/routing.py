"""LaravelPy Routing Engine."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# Container is loaded from sibling module
import importlib.util
import os

_this_dir = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "laravelpy_container",
    os.path.join(_this_dir, "container.py"),
)
_container_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_container_mod)
Container = _container_mod.Container
BindingScope = _container_mod.BindingScope


class Route:
    """
    LaravelPy Route class.

    Represents a single route with method, path, action, and middleware.
    """

    def __init__(
        self,
        method: str,
        path: str,
        action: Optional[Callable] = None,
        name: Optional[str] = None,
        middleware: Optional[List[str]] = None,
    ) -> None:
        self.method = method.upper()
        self.path = path
        self.action = action
        self.name = name
        self.middleware = middleware or []
        self._middleware_aliases: Dict[str, str] = {}
        self._where_constraints: Dict[str, str] = {}
        self._subdomain: Optional[str] = None
        self._controller: Optional[type] = None
        self._uses: Optional[str] = None

    def name(self, name: str) -> "Route":
        """Name the route."""
        self.name = name
        return self

    def middleware(self, middleware: List[str]) -> "Route":
        """Add middleware to the route."""
        self.middleware = middleware
        return self

    def where(self, key: str, pattern: str) -> "Route":
        """Add a where constraint for a route parameter."""
        self._where_constraints[key] = pattern
        return self

    def subdomain(self, subdomain: str) -> "Route":
        """Set subdomain for the route."""
        self._subdomain = subdomain
        return self

    def uses(self, uses: str) -> "Route":
        """Set the controller/action uses."""
        self._uses = uses
        return self

    def matches(self, method: str, path: str) -> bool:
        """Check if this route matches the given method and path."""
        if self.method != method.upper() and self.method != "*" and self.method != "ANY":
            return False

        # Simple path matching - check if path starts with route path
        # In full implementation, this would handle parameters, constraints, etc.
        if path == self.path:
            return True

        # Check for parameterized routes
        if "{" in self.path and "}" in self.path:
            # Convert route path to regex pattern
            import re
            pattern = self._convert_to_pattern(self.path)
            if re.match(f"^{pattern}$", path):
                return True

        return False

    def _convert_to_pattern(self, path: str) -> str:
        """Convert a route path to a regex pattern."""
        import re

        # Escape special regex characters except {parameter}
        result = ""
        i = 0
        while i < len(path):
            if path[i] == '{':
                # Find closing brace
                j = path.index('}', i)
                param = path[i + 1:j]
                # Check for optional parameter (param?)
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


class Router:
    """
    LaravelPy Router.

    Collects routes and matches incoming requests to the appropriate route.
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self._routes: List[Route] = []
        self._groups: List[dict] = []

    def get(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define a GET route."""
        route = Route("GET", path, action, **kwargs)
        self._routes.append(route)
        return route

    def post(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define a POST route."""
        route = Route("POST", path, action, **kwargs)
        self._routes.append(route)
        return route

    def put(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define a PUT route."""
        route = Route("PUT", path, action, **kwargs)
        self._routes.append(route)
        return route

    def patch(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define a PATCH route."""
        route = Route("PATCH", path, action, **kwargs)
        self._routes.append(route)
        return route

    def delete(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define a DELETE route."""
        route = Route("DELETE", path, action, **kwargs)
        self._routes.append(route)
        return route

    def options(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define an OPTIONS route."""
        route = Route("OPTIONS", path, action, **kwargs)
        self._routes.append(route)
        return route

    def head(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define a HEAD route."""
        route = Route("HEAD", path, action, **kwargs)
        self._routes.append(route)
        return route

    def any(self, path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
        """Define an ANY route (matches any method)."""
        route = Route("ANY", path, action, **kwargs)
        self._routes.append(route)
        return route

    def match(self, method: str, path: str) -> Optional[Route]:
        """
        Match a route for the given HTTP method and path.

        :param method: HTTP method (GET, POST, etc.)
        :param path: URL path
        :return: Matched Route or None
        """
        for route in self._routes:
            if route.matches(method, path):
                return route
        return None

    def group(self, **kwargs: Any) -> "Router":
        """Create a route group with shared configuration."""
        group: dict = {
            "prefix": kwargs.get("prefix", ""),
            "middleware": kwargs.get("middleware", []),
            "namespace": kwargs.get("namespace"),
            "name_prefix": kwargs.get("name_prefix"),
            "subdomain": kwargs.get("subdomain"),
            "routes": [],  # Will be populated when the group context exits
        }
        self._groups.append(group)
        # Return a sub-router that will add routes to this group
        sub_router = Router(self.app)
        # We need to track that routes added to sub_router should go to the group
        # For simplicity, we'll use a different approach - add routes directly
        return sub_router

    def get_routes(self) -> List[Route]:
        """Get all registered routes."""
        return self._routes

    def clear(self) -> None:
        """Clear all routes (for caching)."""
        self._routes = []

    def cache(self) -> None:
        """Cache all routes for production."""
        # In a production implementation, this would serialize routes
        # For now, just mark as cached
        pass


# Make Route classmethods available for routes/web.py
import importlib

def _add_route_classmethods():
    _route_classmethods = {}
    for method_name, http_method in [
        ("get", "GET"),
        ("post", "POST"),
        ("put", "PUT"),
        ("patch", "PATCH"),
        ("delete", "DELETE"),
        ("options", "OPTIONS"),
        ("head", "HEAD"),
    ]:
        if not hasattr(Route, method_name):
            def make_classmethod(http_method):
                @classmethod
                def f(cls, path, action=None, **kwargs):
                    route = Route(http_method, path, action, **kwargs)
                    return route
                return f
            _route_classmethods[method_name] = make_classmethod(http_method)
            setattr(Route, method_name, _route_classmethods[method_name])

_add_route_classmethods()

# Helper functions for fluent route API

def get(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create a GET route."""
    return Route("GET", path, action, **kwargs)


def post(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create a POST route."""
    return Route("POST", path, action, **kwargs)


def put(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create a PUT route."""
    return Route("PUT", path, action, **kwargs)


def patch(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create a PATCH route."""
    return Route("PATCH", path, action, **kwargs)


def delete(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create a DELETE route."""
    return Route("DELETE", path, action, **kwargs)


def options(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create an OPTIONS route."""
    return Route("OPTIONS", path, action, **kwargs)


def head(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create a HEAD route."""
    return Route("HEAD", path, action, **kwargs)


def any_route(path: str, action: Optional[Callable] = None, **kwargs: Any) -> Route:
    """Create an ANY route."""
    return Route("ANY", path, action, **kwargs)


def resource(prefix: str, controller: type, **kwargs: Any) -> List[Route]:
    """Create resource routes for a controller."""
    routes: List[Route] = []
    # Generate standard resource routes
    # Index, create, show, edit, update, destroy

    # GET /resource - Index
    routes.append(Route("GET", f"{prefix}", controller.index, name=f"{prefix}.index"))
    # GET /resource/create - Create
    routes.append(Route("GET", f"{prefix}/create", controller.create, name=f"{prefix}.create"))
    # GET /resource/{id} - Show
    routes.append(Route("GET", f"{prefix}/{{id}}", controller.show, name=f"{prefix}.show"))
    # PUT/PATCH /resource/{id} - Update
    routes.append(Route("PUT", f"{prefix}/{{id}}", controller.update, name=f"{prefix}.update"))
    routes.append(Route("PATCH", f"{prefix}/{{id}}", controller.update, name=f"{prefix}.update"))
    # DELETE /resource/{id} - Destroy
    routes.append(Route("DELETE", f"{prefix}/{{id}}", controller.destroy, name=f"{prefix}.destroy"))
    # POST /resource - Store
    routes.append(Route("POST", f"{prefix}", controller.store, name=f"{prefix}.store"))

    return routes


def api_resource(prefix: str, controller: type, **kwargs: Any) -> List[Route]:
    """Create API resource routes for a controller."""
    routes: List[Route] = []
    # API resource routes (without create/edit)

    # GET /api/resource - Index
    routes.append(Route("GET", f"{prefix}", controller.index, name=f"{prefix}.index"))
    # GET /api/resource/{id} - Show
    routes.append(Route("GET", f"{prefix}/{{id}}", controller.show, name=f"{prefix}.show"))
    # POST /api/resource - Store
    routes.append(Route("POST", f"{prefix}", controller.store, name=f"{prefix}.store"))
    # PUT/PATCH /api/resource/{id} - Update
    routes.append(Route("PUT", f"{prefix}/{{id}}", controller.update, name=f"{prefix}.update"))
    routes.append(Route("PATCH", f"{prefix}/{{id}}", controller.update, name=f"{prefix}.update"))
    # DELETE /api/resource/{id} - Destroy
    routes.append(Route("DELETE", f"{prefix}/{{id}}", controller.destroy, name=f"{prefix}.destroy"))

    return routes
