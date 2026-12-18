"""LaravelPy Rate Limiter."""
from __future__ import annotations

import sys
import os
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

# Load responses module
sys.path.insert(0, r'D:\Python\LaravelPy\packages\laravelpy-core')
import importlib.util
spec = importlib.util.spec_from_file_location('laravelpy_responses', r'D:\Python\LaravelPy\packages\laravelpy-core\responses.py')
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
JsonResponse = res_mod.JsonResponse

spec = importlib.util.spec_from_file_location('laravelpy_exceptions', r'D:\Python\LaravelPy\packages\laravelpy-core\exceptions.py')
ex_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex_mod)
TooManyRequestsException = ex_mod.TooManyRequestsException


class RateLimiter:
    """
    LaravelPy Rate Limiter.

    Provides rate limiting functionality with multiple storage backends.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._stores: Dict[str, "RateLimiterStore"] = {
            "memory": InMemoryStore(),
        }

    def limiter(self, name: str = "default") -> "RateLimiterInstance":
        """Get a rate limiter instance."""
        store = self._stores.get("memory", InMemoryStore())
        return RateLimiterInstance(store)

    def create(self, key: str, max_attempts: int, decay_minutes: float = 1) -> "RateLimiterInstance":
        """Create a rate limiter for a specific key."""
        return self.limiter().configure(key, max_attempts, decay_minutes)


class InMemoryStore:
    """
    In-memory rate limiter store.

    For production, use Redis or database-backed stores.
    """

    def __init__(self) -> None:
        self._hits: Dict[str, List[float]] = {}

    def hit(self, key: str, decay_minutes: float = 1) -> int:
        """Record a hit and return the number of hits in the window."""
        now = time.time()
        window_start = now - (decay_minutes * 60)

        if key not in self._hits:
            self._hits[key] = []

        # Clean old hits
        self._hits[key] = [hit for hit in self._hits[key] if hit > window_start]

        # Add new hit
        self._hits[key].append(now)

        return len(self._hits[key])

    def too_many_attempts(self, key: str, max_attempts: int, decay_minutes: float = 1) -> bool:
        """Check if too many attempts have been made."""
        hits = self.hit(key, decay_minutes)
        return hits > max_attempts

    def remaining(self, key: str, max_attempts: int, decay_minutes: float = 1) -> int:
        """Get remaining attempts."""
        hits = len(self._hits.get(key, []))
        return max(0, max_attempts - hits)

    def reset(self, key: str) -> None:
        """Reset the counter for a key."""
        if key in self._hits:
            del self._hits[key]

    def available_in(self, key: str, decay_minutes: float = 1) -> int:
        """Get seconds until next attempt is available."""
        hits = self._hits.get(key, [])
        if not hits:
            return 0

        oldest = min(hits)
        available = oldest + (decay_minutes * 60) - time.time()
        return max(0, int(available))


class RateLimiterInstance:
    """
    Rate limiter instance for a specific key.
    """

    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def configure(self, key: str, max_attempts: int, decay_minutes: float = 1) -> "RateLimiterInstance":
        """Configure the limiter for a key."""
        self.key = key
        self.max_attempts = max_attempts
        self.decay_minutes = decay_minutes
        return self

    def attempt(self, callback: Callable) -> Any:
        """
        Attempt to execute the callback if not rate limited.

        :param callback: The callback to execute
        :return: Callback result or raises TooManyRequestsException
        """
        if self.store.too_many_attempts(self.key, self.max_attempts, self.decay_minutes):
            from .exceptions import TooManyRequestsException
            retry_after = self.store.available_in(self.key, self.decay_minutes)
            raise TooManyRequestsException(
                "Too Many Requests",
                retry_after=retry_after
            )

        result = callback()
        return result

    def too_many_attempts(self) -> bool:
        """Check if too many attempts have been made."""
        return self.store.too_many_attempts(self.key, self.max_attempts, self.decay_minutes)

    def remaining(self) -> int:
        """Get remaining attempts."""
        return self.store.remaining(self.key, self.max_attempts, self.decay_minutes)

    def reset(self) -> None:
        """Reset the counter."""
        self.store.reset(self.key)

    def available_in(self) -> int:
        """Get seconds until next attempt is available."""
        return self.store.available_in(self.key, self.decay_minutes)


class RateLimitMiddleware:
    """
    LaravelPy Rate Limit Middleware.

    Applies rate limiting to routes based on configuration.
    Supports:
    - Global rate limiting
    - Per-route rate limiting
    - Custom key resolvers (IP, user, etc.)
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self.rate_limiter = RateLimiter(app)

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Handle rate limiting for the request."""
        if self.app is None:
            return next_middleware(request)

        # Get rate limit config
        config = self._get_rate_limit_config(request)

        if not config:
            return next_middleware(request)

        # Resolve the rate limit key
        key = self._resolve_key(request, config)

        # Check rate limit
        limiter = self.rate_limiter.create(key, config["max_attempts"], config["decay_minutes"])

        if limiter.too_many_attempts():
            retry_after = limiter.available_in()
            return JsonResponse(
                {"error": "Too Many Requests", "message": "Rate limit exceeded"},
                status=429,
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(config["max_attempts"]),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + retry_after),
                }
            )

        # Process request
        response = next_middleware(request)

        # Add rate limit headers to response
        if hasattr(response, "headers"):
            response.headers["X-RateLimit-Limit"] = str(config["max_attempts"])
            response.headers["X-RateLimit-Remaining"] = str(limiter.remaining())
            if limiter.available_in() > 0:
                response.headers["X-RateLimit-Reset"] = str(int(time.time()) + limiter.available_in())

        return response

    def _get_rate_limit_config(self, request: Any) -> Optional[Dict[str, Any]]:
        """Get rate limit configuration for the request."""
        # Check route-specific config first
        # For now, use global config
        rate_limit_config = self.app.config_get("rate_limit", None)

        if rate_limit_config is None:
            return None

        # Support both simple and route-specific configs
        if isinstance(rate_limit_config, dict):
            if "max_attempts" in rate_limit_config:
                # Simple global config
                return {
                    "max_attempts": rate_limit_config.get("max_attempts", 60),
                    "decay_minutes": rate_limit_config.get("decay_minutes", 1),
                    "key_resolver": rate_limit_config.get("key_resolver", "ip"),
                }
            else:
                # Route-specific config (path -> config)
                path = request.path
                for route_path, config in rate_limit_config.items():
                    if self._match_path(route_path, path):
                        return {
                            "max_attempts": config.get("max_attempts", 60),
                            "decay_minutes": config.get("decay_minutes", 1),
                            "key_resolver": config.get("key_resolver", "ip"),
                        }

        return None

    def _match_path(self, pattern: str, path: str) -> bool:
        """Match a path against a pattern."""
        if pattern == "*":
            return True
        if pattern == path:
            return True

        import re
        regex_pattern = pattern.replace("*", ".*")
        try:
            return bool(re.match(f"^{regex_pattern}$", path))
        except re.error:
            return False

    def _resolve_key(self, request: Any, config: Dict[str, Any]) -> str:
        """Resolve the rate limit key based on configuration."""
        key_resolver = config.get("key_resolver", "ip")

        if key_resolver == "ip":
            # Get IP from request
            return self._get_client_ip(request)
        elif key_resolver == "user":
            # Use user ID if authenticated
            user = getattr(request, "user", None)
            if user:
                return f"user:{user.get('id', 'unknown')}"
            return self._get_client_ip(request)
        elif callable(key_resolver):
            # Custom resolver
            return key_resolver(request)
        else:
            # Default to IP
            return self._get_client_ip(request)

    def _get_client_ip(self, request: Any) -> str:
        """Get client IP from request."""
        # Check headers for forwarded IP (behind proxy)
        forwarded = request.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP", "")
        if real_ip:
            return real_ip

        # Fallback to remote address (would need actual request object)
        return "unknown"


def rate_limit(max_attempts: int = 60, decay_minutes: float = 1, key: str = "ip") -> Callable:
    """
    Decorator for rate limiting a route.

    :param max_attempts: Maximum attempts allowed
    :param decay_minutes: Time window in minutes
    :param key: Key resolver ('ip', 'user', or callable)
    :return: Middleware function
    """
    def decorator(app: Any):
        return RateLimitMiddleware(app)
    return decorator