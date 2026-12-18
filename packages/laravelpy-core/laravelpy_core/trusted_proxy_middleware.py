"""LaravelPy Trusted Proxy Middleware.

Handles proxy headers to determine the true client IP address.
Configuration keys (app.config_get("trusted_proxy", {})):
- trusted_proxy.headers: list of header names to trust (default ["X-Forwarded-For", "X-Real-IP"]).
- trusted_proxy.ip_attribute: attribute name on request to store the resolved IP (default "client_ip").
"""

from __future__ import annotations

from typing import Any, Callable, List

import sys
import os
import importlib.util

# Load responses for error handling
sys.path.insert(0, r'D:\Python\LaravelPy\packages\laravelpy-core')
spec = importlib.util.spec_from_file_location('laravelpy_responses', r'D:\Python\LaravelPy\packages\laravelpy-core\responses.py')
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
JsonResponse = res_mod.JsonResponse


class TrustedProxyMiddleware:
    """Resolve the real client IP from trusted proxy headers."""

    def __init__(self, app: Any = None) -> None:
        self.app = app
        # default config values
        self._default_headers = ["X-Forwarded-For", "X-Real-IP"]
        self._ip_attr = "client_ip"

    def _get_config(self) -> dict:
        if self.app is None:
            return {}
        cfg = self.app.config_get("trusted_proxy", {})
        # Apply defaults if not present
        cfg.setdefault("headers", self._default_headers)
        cfg.setdefault("ip_attribute", self._ip_attr)
        return cfg

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Attach the resolved IP to the request and continue.

        If no trusted headers are present the original request remains unchanged.
        """
        if self.app is None:
            return next_middleware(request)

        cfg = self._get_config()
        headers_to_trust: List[str] = cfg.get("headers", self._default_headers)
        ip_attr: str = cfg.get("ip_attribute", self._ip_attr)

        # Resolve in order of priority
        client_ip = None
        for header in headers_to_trust:
            val = request.headers.get(header)
            if val:
                # X-Forwarded-For may contain a list, take first non‑empty entry
                client_ip = val.split(',')[0].strip()
                break

        # Fallback to remote address if present on request
        if not client_ip:
            client_ip = getattr(request, "remote_addr", None) or getattr(request, "ip", None)

        # Attach attribute for downstream middleware / controllers
        if client_ip:
            setattr(request, ip_attr, client_ip)

        return next_middleware(request)
