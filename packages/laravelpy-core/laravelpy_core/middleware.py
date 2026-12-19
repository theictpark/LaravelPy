"""LaravelPy Middleware Pipeline."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set

import importlib.util
import os
import sys

# Get the directory of this file to load sibling modules
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

# Load Application from sibling module
spec_a = importlib.util.spec_from_file_location(
    "laravelpy_application",
    os.path.join(_this_dir, "application.py"),
)
_app_mod = importlib.util.module_from_spec(spec_a)
spec_a.loader.exec_module(_app_mod)
Application = _app_mod.Application

# Load Container from sibling module
spec_c = importlib.util.spec_from_file_location(
    "laravelpy_container",
    os.path.join(_this_dir, "container.py"),
)
_container_mod = importlib.util.module_from_spec(spec_c)
spec_c.loader.exec_module(_container_mod)
Container = _container_mod.Container

# Load Responses from sibling module
spec_r = importlib.util.spec_from_file_location(
    "laravelpy_responses",
    os.path.join(_this_dir, "responses.py"),
)
_responses_mod = importlib.util.module_from_spec(spec_r)
spec_r.loader.exec_module(_responses_mod)
Response = _responses_mod.Response

# Load Exceptions from sibling module
spec_e = importlib.util.spec_from_file_location(
    "laravelpy_exceptions",
    os.path.join(_this_dir, "exceptions.py"),
)
_exceptions_mod = importlib.util.module_from_spec(spec_e)
spec_e.loader.exec_module(_exceptions_mod)
HttpException = _exceptions_mod.HttpException
NotFoundHttpException = _exceptions_mod.NotFoundHttpException
MethodNotAllowedHttpException = _exceptions_mod.MethodNotAllowedHttpException


class MiddlewarePipeline:
    """
    LaravelPy Middleware Pipeline.

    Manages the execution of middleware in the correct order.
    Supports global middleware, route middleware, and middleware groups.
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self._global_middleware: List[type] = []
        self._route_middleware: Dict[str, type] = {}
        self._middleware_aliases: Dict[str, str] = {}
        self._middleware_priority: Dict[type, int] = {}
        self._excluded_paths: Set[str] = set()

        # Initialize from app config if available
        self._init_from_app()

    def _init_from_app(self) -> None:
        """Initialize middleware from application configuration."""
        # Read from app config
        global_middleware = self.app.config_get("app.global_middleware", [])
        if global_middleware:
            for mw in global_middleware:
                self.use(mw)

    def use(self, middleware: type) -> None:
        """Add global middleware."""
        self._global_middleware.append(middleware)

        # Set default priority if not set
        if middleware not in self._middleware_priority:
            self._middleware_priority[middleware] = 0

    def alias(self, alias: str, actual: str) -> None:
        """Alias a middleware name."""
        self._middleware_aliases[alias] = actual

    def push(self, middleware: type, priority: int = 0) -> None:
        """Push middleware with a specific priority."""
        self._global_middleware.append(middleware)
        self._middleware_priority[middleware] = priority
        # Re-sort by priority
        self._global_middleware.sort(key=lambda m: self._middleware_priority.get(m, 0))

    def run_global_middleware(self, request: Any) -> Any:
        """
        Run all global middleware.

        :param request: The incoming Request object
        :return: The modified Request/Response object
        """

        # Build the middleware chain with priorities
        sorted_middleware = sorted(
            self._global_middleware,
            key=lambda m: self._middleware_priority.get(m, 0)
        )

        def next_middleware(i: int = 0) -> Any:
            """Chain middleware execution."""
            if i >= len(sorted_middleware):
                # No more middleware, continue to route matching
                return request

            mw_class = sorted_middleware[i]
            try:
                # Instantiate middleware if it's a class
                if isinstance(mw_class, type):
                    mw_instance = mw_class()
                else:
                    mw_instance = mw_class

                # Call the middleware's handle method
                result = mw_instance.handle(request, lambda r: next_middleware(i + 1))

                # Middleware may return a Response (short-circuit)
                if isinstance(result, Response):
                    return result

                return result
            except Exception:
                # Middleware error - could be handled here
                return request

        return next_middleware(0)

    def run_route_middleware(
        self, request: Any, route: Any
    ) -> Any:
        """
        Run route-specific middleware.

        :param request: The incoming Request object
        :param route: The matched Route object or dict
        :return: The modified Request/Response object
        """
        # Handle both Route objects and dict routes from app.route()
        if isinstance(route, dict):
            mw_names = route.get("middleware", [])
        else:
            mw_names = route.middleware

        # Resolve middleware names to classes
        mw_classes: List[type] = []
        for mw_name in mw_names:
            # Check if it's an alias
            actual_name = self._middleware_aliases.get(mw_name, mw_name)
            mw_class = self._resolve_middleware_class(actual_name)
            if mw_class is not None:
                mw_classes.append(mw_class)

        # Execute middleware chain
        def next_middleware(i: int = 0) -> Any:
            """Chain route middleware execution."""
            if i >= len(mw_classes):
                # No more route middleware, execute controller
                return request

            mw_class = mw_classes[i]
            try:
                if isinstance(mw_class, type):
                    mw_instance = mw_class()
                else:
                    mw_instance = mw_class

                result = mw_instance.handle(request, lambda r: next_middleware(i + 1))

                if isinstance(result, Response):
                    return result

                return result
            except Exception:
                return request

        return next_middleware(0)

    def _resolve_middleware_class(self, name: str) -> Optional[type]:
        """Resolve a middleware name to a class."""
        # Check direct registration
        for mw in self._global_middleware:
            if mw.__name__ == name or mw.__name__.replace("Middleware", "") == name:
                return mw

        # Check aliases
        if name in self._middleware_aliases:
            actual = self._middleware_aliases[name]
            # Find the actual class
            for mw in self._global_middleware:
                if mw.__name__ == actual or mw.__name__.replace("Middleware", "") == actual:
                    return mw

        # Check app config
        configured = self.app.config_get("middleware", {})
        if name in configured:
            # Load the class
            from importlib import import_module
            try:
                module_name, class_name = configured[name].rsplit(".", 1)
                module = import_module(module_name)
                return getattr(module, class_name)
            except Exception:
                pass

        return None

    def exclude(self, path: str) -> None:
        """Exclude a path from middleware execution."""
        self._excluded_paths.add(path)

    def should_skip_middleware(self, path: str) -> bool:
        """Check if middleware should be skipped for the given path."""
        import fnmatch
        for pattern in self._excluded_paths:
            if fnmatch.fnmatch(path, pattern):
                return True
        return False