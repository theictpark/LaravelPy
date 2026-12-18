"""LaravelPy CORS Middleware."""
from __future__ import annotations

import sys
import os
from typing import Any, Callable, Dict, List, Optional, Union

# Load responses module
sys.path.insert(0, r'D:\Python\LaravelPy\packages\laravelpy-core')
import importlib.util
spec = importlib.util.spec_from_file_location('laravelpy_responses', r'D:\Python\LaravelPy\packages\laravelpy-core\responses.py')
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
Response = res_mod.Response
JsonResponse = res_mod.JsonResponse


class CorsMiddleware:
    """
    LaravelPy CORS Middleware.

    Handles Cross-Origin Resource Sharing (CORS) for the application.
    Supports configuration via app.config with keys:
    - cors.paths: List of paths to apply CORS to (default: ['*'])
    - cors.allowed_methods: List of allowed HTTP methods (default: ['*'])
    - cors.allowed_origins: List of allowed origins (default: ['*'])
    - cors.allowed_origins_patterns: List of allowed origin patterns (default: [])
    - cors.allowed_headers: List of allowed headers (default: ['*'])
    - cors.exposed_headers: List of exposed headers (default: [])
    - cors.max_age: Max age for preflight cache (default: 0)
    - cors.supports_credentials: Whether to allow credentials (default: False)
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """
        Handle CORS for the request.

        :param request: The incoming request
        :param next_middleware: The next middleware in the chain
        :return: Response with CORS headers
        """
        if self.app is None:
            return next_middleware(request)

        # Get CORS config from app
        config = self._get_cors_config()

        # Check if this path should have CORS applied
        if not self._should_apply_cors(request.path, config):
            return next_middleware(request)

        # Handle preflight OPTIONS request
        if request.method == "OPTIONS":
            return self._handle_preflight(request, config)

        # Process actual request
        response = next_middleware(request)

        # Add CORS headers to response
        return self._add_cors_headers(response, request, config)

    def _get_cors_config(self) -> Dict[str, Any]:
        """Get CORS configuration from app config."""
        if self.app is None:
            return {}

        cors_config = self.app.config_get("cors", {})

        # Defaults
        defaults = {
            "paths": ["*"],
            "allowed_methods": ["*"],
            "allowed_origins": ["*"],
            "allowed_origins_patterns": [],
            "allowed_headers": ["*"],
            "exposed_headers": [],
            "max_age": 0,
            "supports_credentials": False,
        }

        # Merge config with defaults
        for key, value in defaults.items():
            if key not in cors_config:
                cors_config[key] = value

        return cors_config

    def _should_apply_cors(self, path: str, config: Dict[str, Any]) -> bool:
        """Check if CORS should be applied to this path."""
        paths = config.get("paths", ["*"])

        for pattern in paths:
            if pattern == "*":
                return True
            if self._match_path(pattern, path):
                return True

        return False

    def _match_path(self, pattern: str, path: str) -> bool:
        """Match a path against a pattern (supports * wildcards)."""
        if pattern == path:
            return True

        # Convert pattern to regex
        import re
        regex_pattern = pattern.replace("*", ".*")
        try:
            return bool(re.match(f"^{regex_pattern}$", path))
        except re.error:
            return False

    def _handle_preflight(self, request: Any, config: Dict[str, Any]) -> Response:
        """Handle preflight OPTIONS request."""
        origin = request.headers.get("Origin", "")
        method = request.headers.get("Access-Control-Request-Method", "")
        headers = request.headers.get("Access-Control-Request-Headers", "")

        # Check if origin is allowed
        if not self._is_origin_allowed(origin, config):
            return JsonResponse(
                {"error": "CORS origin not allowed"},
                status=403
            )

        # Check if method is allowed
        allowed_methods = config.get("allowed_methods", ["*"])
        if method and "*" not in allowed_methods and method not in allowed_methods:
            return JsonResponse(
                {"error": "CORS method not allowed"},
                status=403
            )

        # Build preflight response
        response = Response("", status=204)
        return self._add_cors_headers(response, request, config)

    def _is_origin_allowed(self, origin: str, config: Dict[str, Any]) -> bool:
        """Check if an origin is allowed."""
        allowed_origins = config.get("allowed_origins", ["*"])
        allowed_patterns = config.get("allowed_origins_patterns", [])

        # Check exact matches
        if "*" in allowed_origins:
            return True
        if origin in allowed_origins:
            return True

        # Check patterns
        import re
        for pattern in allowed_patterns:
            try:
                if re.match(pattern, origin):
                    return True
            except re.error:
                continue

        return False

    def _add_cors_headers(
        self,
        response: Response,
        request: Any,
        config: Dict[str, Any]
    ) -> Response:
        """Add CORS headers to response."""
        origin = request.headers.get("Origin", "")

        # Check if origin is allowed
        if not self._is_origin_allowed(origin, config):
            return response

        # Set Access-Control-Allow-Origin
        if "*" in config.get("allowed_origins", ["*"]):
            if config.get("supports_credentials", False):
                # When credentials are allowed, must specify exact origin
                response.headers["Access-Control-Allow-Origin"] = origin
            else:
                response.headers["Access-Control-Allow-Origin"] = "*"
        else:
            response.headers["Access-Control-Allow-Origin"] = origin

        # Set other CORS headers
        if config.get("allowed_methods") and "*" not in config.get("allowed_methods", []):
            response.headers["Access-Control-Allow-Methods"] = ", ".join(config["allowed_methods"])

        if config.get("allowed_headers") and "*" not in config.get("allowed_headers", []):
            response.headers["Access-Control-Allow-Headers"] = ", ".join(config["allowed_headers"])

        if config.get("exposed_headers"):
            response.headers["Access-Control-Expose-Headers"] = ", ".join(config["exposed_headers"])

        if config.get("max_age", 0) > 0:
            response.headers["Access-Control-Max-Age"] = str(config["max_age"])

        if config.get("supports_credentials", False):
            response.headers["Access-Control-Allow-Credentials"] = "true"

        return response


def cors() -> CorsMiddleware:
    """Create a CORS middleware instance."""
    return CorsMiddleware()