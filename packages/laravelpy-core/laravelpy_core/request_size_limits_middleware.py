"""LaravelPy Request Size Limits Middleware.

Enforces payload size constraints on incoming HTTP requests.
Configuration keys (app.config_get("request_size_limits", {})):
- request_size_limits.max_size: max allowed content length in bytes (default: 10 * 1024 * 1024 / 10MB).
- request_size_limits.paths: dict mapping path patterns to max_size overrides.
"""

from __future__ import annotations

from typing import Any, Callable, Dict

import sys
import os
import importlib.util

sys.path.insert(0, r'D:\Python\LaravelPy\packages\laravelpy-core')
spec = importlib.util.spec_from_file_location('laravelpy_responses', r'D:\Python\LaravelPy\packages\laravelpy-core\responses.py')
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
JsonResponse = res_mod.JsonResponse


class RequestSizeLimitsMiddleware:
    """Rejects payload sizes larger than configured maximums with a 413 response."""

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._default_max_size = 10 * 1024 * 1024  # 10MB default

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        if self.app is None:
            return next_middleware(request)

        # Config lookup
        cfg = self.app.config_get("request_size_limits", {})
        global_max = cfg.get("max_size", self._default_max_size)

        # Check path overrides
        path = getattr(request, 'path', '/')
        path_overrides: Dict[str, int] = cfg.get("paths", {})
        import fnmatch
        for pattern, override_size in path_overrides.items():
            if fnmatch.fnmatch(path, pattern):
                global_max = override_size
                break

        # Check request headers for Content-Length
        content_length_str = request.headers.get("Content-Length") or request.headers.get("content-length")
        if content_length_str:
            try:
                length = int(content_length_str)
                if length > global_max:
                    return JsonResponse(
                        {
                            "error": "Payload Too Large",
                            "message": f"The request payload exceeds the maximum allowed size of {global_max} bytes."
                        },
                        status=413
                    )
            except ValueError:
                pass  # Ignore invalid Content-Length headers, let body read handle it

        # If request body is available, check its byte length as fallback
        if hasattr(request, 'body') and isinstance(request.body, (bytes, bytearray)):
            if len(request.body) > global_max:
                return JsonResponse(
                    {
                        "error": "Payload Too Large",
                        "message": f"The request payload exceeds the maximum allowed size of {global_max} bytes."
                    },
                    status=413
                )

        return next_middleware(request)
