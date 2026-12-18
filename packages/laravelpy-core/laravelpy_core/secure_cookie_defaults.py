"""LaravelPy Secure Cookie Defaults Middleware / Helper.

Ensures that session and application cookies have secure defaults:
- HttpOnly (prevent JS access)
- Secure (HTTPS only when in production)
- SameSite ('Lax' or 'Strict')
"""

from __future__ import annotations

from typing import Any, Callable


class SecureCookieDefaultsMiddleware:
    """Enforces secure defaults on Set-Cookie headers in responses."""

    def __init__(self, app: Any = None) -> None:
        self.app = app

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        response = next_middleware(request)

        if not hasattr(response, 'headers'):
            return response

        # Check for Set-Cookie header
        set_cookie = response.headers.get("Set-Cookie") or response.headers.get("set-cookie")
        if set_cookie:
            # Apply secure defaults if missing
            updated = self._apply_defaults(set_cookie)
            response.headers["Set-Cookie"] = updated

        return response

    def _apply_defaults(self, cookie_header: str) -> str:
        parts = [p.strip() for p in cookie_header.split(";")]
        base = parts[0]
        directives = {p.split("=")[0].lower(): p for p in parts[1:] if "=" in p}
        # also store flag-only directives like Secure, HttpOnly
        for p in parts[1:]:
            if "=" not in p:
                directives[p.lower()] = p

        # Check and enforce Secure
        is_prod = self.app is not None and getattr(self.app, 'environment', 'development') == 'production'
        if "secure" not in directives and is_prod:
            directives["secure"] = "Secure"

        # Check and enforce HttpOnly
        if "httponly" not in directives:
            directives["httponly"] = "HttpOnly"

        # Check and enforce SameSite
        if "samesite" not in directives:
            directives["samesite"] = "SameSite=Lax"

        # Rebuild cookie header
        all_parts = [base] + list(directives.values())
        return "; ".join(all_parts)
