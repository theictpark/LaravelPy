"""LaravelPy Middleware Groups - web and api stacks."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

import importlib.util
import os
import sys

# Load core modules
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _this_dir)

spec = importlib.util.spec_from_file_location('laravelpy_responses', os.path.join(_this_dir, 'responses.py'))
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
Response = res_mod.Response
JsonResponse = res_mod.JsonResponse

spec = importlib.util.spec_from_file_location('laravelpy_exceptions', os.path.join(_this_dir, 'exceptions.py'))
ex_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex_mod)
HttpException = ex_mod.HttpException


class EncryptCookiesMiddleware:
    """
    LaravelPy Encrypt Cookies Middleware.

    Encrypts and decrypts cookies for security.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._except: List[str] = []

    def except_(self, cookies: List[str]) -> "EncryptCookiesMiddleware":
        """Add cookies to the exception list."""
        self._except = cookies
        return self

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Handle the request."""
        if self.app is None:
            return next_middleware(request)

        # Decrypt incoming cookies
        if hasattr(request, 'cookies'):
            decrypted = {}
            for name, value in request.cookies.items():
                if name not in self._except:
                    decrypted[name] = self._decrypt(value)
                else:
                    decrypted[name] = value
            request.cookies = decrypted

        response = next_middleware(request)

        # Encrypt outgoing cookies
        if hasattr(response, 'headers') and 'Set-Cookie' in response.headers:
            # In a real implementation, this would encrypt cookie values
            pass

        return response

    def _decrypt(self, value: str) -> str:
        """Decrypt a cookie value."""
        # Simplified - would use app.encrypter in real implementation
        return value


class AddQueuedCookiesToResponse:
    """
    LaravelPy Add Queued Cookies to Response.

    Adds queued cookies to the response headers.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Handle the request."""
        response = next_middleware(request)
        # Queue cookies would be added here
        return response


class StartSessionMiddleware:
    """
    LaravelPy Start Session Middleware.

    Starts the session for the current request.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Start session and process request."""
        if self.app is None:
            return next_middleware(request)

        # Get session manager from container
        try:
            session_manager = self.app.container.resolve("session")
            session = session_manager.pull(request)
            request.session = session
        except Exception:
            # Session not configured, continue without
            pass

        response = next_middleware(request)

        # Save session
        if hasattr(request, 'session'):
            try:
                session_manager.push(request.session)
            except Exception:
                pass

        return response


class VerifyCsrfTokenMiddleware:
    """
    LaravelPy Verify CSRF Token Middleware.

    Validates CSRF tokens on state-changing requests.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._except: List[str] = []

    def except_(self, urls: List[str]) -> "VerifyCsrfTokenMiddleware":
        """Add URLs to the exception list."""
        self._except = urls
        return self

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Verify CSRF token."""
        method = getattr(request, 'method', 'GET')

        # Only check state-changing methods
        if method not in ("POST", "PUT", "PATCH", "DELETE"):
            return next_middleware(request)

        # Check if path is in exception list
        path = getattr(request, 'path', '/')
        import fnmatch
        for pattern in self._except:
            if fnmatch.fnmatch(path, pattern):
                return next_middleware(request)

        # Get CSRF token from request
        csrf_token = (
            request.cookies.get("XSRF-TOKEN")
            or request.headers.get("X-CSRF-TOKEN")
            or request.headers.get("X-XSRF-TOKEN")
            or (hasattr(request, 'form') and request.form.get("_token"))
        )

        # Get expected token from session
        expected_token = None
        if hasattr(request, 'session'):
            expected_token = request.session.get("_token")

        if not csrf_token or not expected_token or csrf_token != expected_token:
            return JsonResponse(
                {"error": "CSRF token mismatch", "message": "The page has expired due to inactivity. Please refresh and try again."},
                status=419,
            )

        return next_middleware(request)


class ShareErrorsFromSession:
    """
    LaravelPy Share Errors From Session Middleware.

    Shares session errors with views.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Share errors from session."""
        if hasattr(request, 'session'):
            errors = request.session.get_flashdata("errors")
            if errors:
                request.view_errors = errors
        return next_middleware(request)


class ThrottleRequestsMiddleware:
    """
    LaravelPy Throttle Requests Middleware.

    Rate limits incoming requests.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._max_attempts = 60
        self._decay_minutes = 1
        self._key_resolver = "ip"

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Throttle the request."""
        if self.app is None:
            return next_middleware(request)

        from packages.laravelpy_core.rate_limiter import RateLimiter, RateLimitMiddleware

        # Get rate limit config
        rate_limiter = RateLimiter(self.app)

        # Resolve key
        key = self._resolve_key(request)

        # Check rate limit
        limiter = rate_limiter.create(key, self._max_attempts, self._decay_minutes)

        if limiter.too_many_attempts():
            retry_after = limiter.available_in()
            return JsonResponse(
                {"error": "Too Many Requests", "message": "Rate limit exceeded"},
                status=429,
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self._max_attempts),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(__import__('time').time()) + retry_after),
                }
            )

        response = next_middleware(request)

        # Add rate limit headers
        if hasattr(response, "headers"):
            response.headers["X-RateLimit-Limit"] = str(self._max_attempts)
            response.headers["X-RateLimit-Remaining"] = str(limiter.remaining())
            if limiter.available_in() > 0:
                response.headers["X-RateLimit-Reset"] = str(int(__import__('time').time()) + limiter.available_in())

        return response

    def _resolve_key(self, request: Any) -> str:
        """Resolve the rate limit key."""
        if self._key_resolver == "ip":
            forwarded = request.headers.get("X-Forwarded-For", "")
            if forwarded:
                return forwarded.split(",")[0].strip()
            real_ip = request.headers.get("X-Real-IP", "")
            if real_ip:
                return real_ip
            return "unknown"
        elif self._key_resolver == "user":
            user = getattr(request, "user", None)
            if user:
                return f"user:{user.get('id', 'unknown')}"
            return self._resolve_key(request)
        return "unknown"


class BindingsMiddleware:
    """
    LaravelPy Bindings Middleware.

    Binds route model bindings.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Bind route model parameters."""
        # Model binding logic would go here
        return next_middleware(request)


# Middleware Group Definitions
MIDDLEWARE_GROUPS: Dict[str, List[type]] = {
    "web": [
        EncryptCookiesMiddleware,
        AddQueuedCookiesToResponse,
        StartSessionMiddleware,
        ShareErrorsFromSession,
        VerifyCsrfTokenMiddleware,
    ],
    "api": [
        ThrottleRequestsMiddleware,
        BindingsMiddleware,
    ],
}


def get_middleware_group(group: str) -> List[type]:
    """Get middleware classes for a group."""
    return MIDDLEWARE_GROUPS.get(group, [])


def register_middleware_groups(app: Any) -> None:
    """Register middleware groups with the application."""
    if not hasattr(app, '_middleware_groups'):
        app._middleware_groups = {}

    for group, middleware in MIDDLEWARE_GROUPS.items():
        app._middleware_groups[group] = middleware


def apply_middleware_group(pipeline: Any, group: str) -> None:
    """Apply a middleware group to a pipeline."""
    middleware = get_middleware_group(group)
    for mw in middleware:
        pipeline.use(mw)


def web_middleware(app: Any = None) -> List[type]:
    """Get web middleware stack."""
    return MIDDLEWARE_GROUPS["web"]


def api_middleware(app: Any = None) -> List[type]:
    """Get api middleware stack."""
    return MIDDLEWARE_GROUPS["api"]