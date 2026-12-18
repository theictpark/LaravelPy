"""LaravelPy Security Headers Middleware."""
from __future__ import annotations

import sys
import os
from typing import Any, Callable, Dict, List, Optional

# Load responses module
sys.path.insert(0, r'D:\Python\LaravelPy\packages\laravelpy-core')
import importlib.util
spec = importlib.util.spec_from_file_location('laravelpy_responses', r'D:\Python\LaravelPy\packages\laravelpy-core\responses.py')
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
Response = res_mod.Response


class SecurityHeadersMiddleware:
    """
    LaravelPy Security Headers Middleware.

    Adds security-related HTTP headers to responses.
    Supports configuration via app.config with keys:
    - security_headers.hsts: HSTS config (enabled, max_age, include_subdomains, preload)
    - security_headers.csp: Content Security Policy config
    - security_headers.frame_options: X-Frame-Options value (DENY, SAMEORIGIN, ALLOW-FROM)
    - security_headers.content_type_options: X-Content-Type-Options (nosniff)
    - security_headers.referrer_policy: Referrer-Policy value
    - security_headers.permissions_policy: Permissions-Policy header
    - security_headers.xss_protection: X-XSS-Protection (0, 1, 1; mode=block)
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app

    def handle(self, request: Any, next_middleware: Callable) -> Any:
        """Add security headers to the response."""
        if self.app is None:
            return next_middleware(request)

        # Get security headers config
        config = self._get_security_config()

        # Process request
        response = next_middleware(request)

        # Add security headers
        return self._add_security_headers(response, config)

    def _get_security_config(self) -> Dict[str, Any]:
        """Get security headers configuration from app config."""
        if self.app is None:
            return {}

        config = self.app.config_get("security_headers", {})

        # Defaults
        defaults = {
            "hsts": {
                "enabled": True,
                "max_age": 31536000,  # 1 year
                "include_subdomains": True,
                "preload": False,
            },
            "csp": None,  # None means disabled, or dict with CSP directives
            "frame_options": "DENY",
            "content_type_options": True,
            "referrer_policy": "strict-origin-when-cross-origin",
            "permissions_policy": None,
            "xss_protection": "1; mode=block",
        }

        # Merge config with defaults
        for key, value in defaults.items():
            if key not in config:
                config[key] = value

        return config

    def _add_security_headers(self, response: Response, config: Dict[str, Any]) -> Response:
        """Add security headers to response."""

        # HSTS (HTTP Strict Transport Security)
        hsts_config = config.get("hsts")
        if hsts_config and hsts_config.get("enabled", True):
            if not isinstance(hsts_config, dict):
                hsts_config = {}

            max_age = hsts_config.get("max_age", 31536000)
            include_subdomains = hsts_config.get("include_subdomains", True)
            preload = hsts_config.get("preload", False)

            hsts_value = f"max-age={max_age}"
            if include_subdomains:
                hsts_value += "; includeSubDomains"
            if preload:
                hsts_value += "; preload"

            response.headers["Strict-Transport-Security"] = hsts_value

        # Content Security Policy
        csp_config = config.get("csp")
        if csp_config:
            if isinstance(csp_config, dict):
                csp_header = self._build_csp_header(csp_config)
            else:
                csp_header = str(csp_config)

            if csp_header:
                response.headers["Content-Security-Policy"] = csp_header

        # X-Frame-Options
        frame_options = config.get("frame_options", "DENY")
        if frame_options:
            response.headers["X-Frame-Options"] = frame_options

        # X-Content-Type-Options
        if config.get("content_type_options", True):
            response.headers["X-Content-Type-Options"] = "nosniff"

        # Referrer-Policy
        referrer_policy = config.get("referrer_policy", "strict-origin-when-cross-origin")
        if referrer_policy:
            response.headers["Referrer-Policy"] = referrer_policy

        # Permissions-Policy
        permissions_policy = config.get("permissions_policy")
        if permissions_policy:
            if isinstance(permissions_policy, dict):
                pp_header = self._build_permissions_policy(permissions_policy)
            else:
                pp_header = str(permissions_policy)

            if pp_header:
                response.headers["Permissions-Policy"] = pp_header

        # X-XSS-Protection
        xss_protection = config.get("xss_protection", "1; mode=block")
        if xss_protection:
            response.headers["X-XSS-Protection"] = xss_protection

        return response

    def _build_csp_header(self, csp_config: Dict[str, List[str]]) -> str:
        """Build CSP header from config dict."""
        directives = []

        for directive, values in csp_config.items():
            if isinstance(values, list):
                value_str = " ".join(values)
            else:
                value_str = str(values)
            directives.append(f"{directive} {value_str}")

        return "; ".join(directives)

    def _build_permissions_policy(self, pp_config: Dict[str, List[str]]) -> str:
        """Build Permissions-Policy header from config dict."""
        directives = []

        for feature, allowlist in pp_config.items():
            if allowlist == ["*"]:
                directives.append(f"{feature}=*")
            elif allowlist == ["none"] or allowlist == []:
                directives.append(f"{feature}=()")
            elif isinstance(allowlist, list) and allowlist:
                origins = " ".join(f'"{origin}"' for origin in allowlist)
                directives.append(f"{feature}=({origins})")
            else:
                directives.append(f"{feature}=()")

        return ", ".join(directives)


def security_headers() -> SecurityHeadersMiddleware:
    """Create a security headers middleware instance."""
    return SecurityHeadersMiddleware()


# Convenience function for common CSP configurations
def csp_preset(name: str) -> Dict[str, List[str]]:
    """Get a preset CSP configuration."""
    presets = {
        "strict": {
            "default-src": ["'self'"],
            "script-src": ["'self'"],
            "style-src": ["'self'"],
            "img-src": ["'self'", "data:", "https:"],
            "font-src": ["'self'"],
            "connect-src": ["'self'"],
            "frame-ancestors": ["'none'"],
            "form-action": ["'self'"],
            "base-uri": ["'self'"],
        },
        "default": {
            "default-src": ["'self'"],
            "script-src": ["'self'", "'unsafe-inline'", "'unsafe-eval'"],
            "style-src": ["'self'", "'unsafe-inline'"],
            "img-src": ["'self'", "data:", "https:"],
            "font-src": ["'self'", "https:"],
            "connect-src": ["'self'"],
        },
        "report_only": {
            "default-src": ["'self'"],
            "script-src": ["'self'"],
            "style-src": ["'self'"],
            "img-src": ["'self'", "data:", "https:"],
            "font-src": ["'self'"],
            "connect-src": ["'self'"],
            "report-uri": ["/csp-report"],
        },
    }
    return presets.get(name, presets["default"])