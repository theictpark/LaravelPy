"""Production hardening utilities for LaravelPy."""

from __future__ import annotations

import secrets
import hashlib
import hmac
import time
import logging
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from functools import wraps

logger = logging.getLogger(__name__)


@dataclass
class SecurityConfig:
    """Security configuration for production hardening."""

    # Encryption
    encryption_key: str = ""
    encryption_algorithm: str = "AES-256-GCM"

    # Session
    session_secure: bool = True
    session_httponly: bool = True
    session_samesite: str = "lax"  # lax, strict, none
    session_lifetime: int = 120  # minutes

    # CSRF
    csrf_enabled: bool = True
    csrf_token_length: int = 32

    # Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds

    # Headers
    hsts_enabled: bool = True
    hsts_max_age: int = 31536000  # 1 year
    hsts_include_subdomains: bool = True
    hsts_preload: bool = True

    csp_enabled: bool = True
    csp_policy: str = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';"

    x_frame_options: str = "SAMEORIGIN"  # DENY, SAMEORIGIN, ALLOW-FROM
    x_content_type_options: str = "nosniff"
    x_xss_protection: str = "1; mode=block"
    referrer_policy: str = "strict-origin-when-cross-origin"
    permissions_policy: str = "geolocation=(), microphone=(), camera=()"

    # Cookies
    cookie_secure: bool = True
    cookie_httponly: bool = True
    cookie_samesite: str = "lax"

    # Logging
    log_sensitive_data: bool = False
    log_level: str = "WARNING"

    # CORS
    cors_enabled: bool = True
    cors_allowed_origins: List[str] = field(default_factory=list)
    cors_allowed_methods: List[str] = field(default_factory=lambda: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    cors_allowed_headers: List[str] = field(default_factory=lambda: ["Content-Type", "Authorization", "X-Requested-With"])
    cors_exposed_headers: List[str] = field(default_factory=list)
    cors_max_age: int = 86400
    cors_supports_credentials: bool = True

    @classmethod
    def production(cls) -> "SecurityConfig":
        """Create production security config."""
        return cls(
            encryption_key="",  # Must be set via env
            session_secure=True,
            session_httponly=True,
            session_samesite="lax",
            csrf_enabled=True,
            rate_limit_enabled=True,
            rate_limit_requests=60,
            rate_limit_window=60,
            hsts_enabled=True,
            csp_enabled=True,
            x_frame_options="SAMEORIGIN",
            cookie_secure=True,
            cookie_httponly=True,
            cookie_samesite="lax",
            log_sensitive_data=False,
            log_level="WARNING",
            cors_allowed_origins=[],  # Must be configured
        )

    @classmethod
    def development(cls) -> "SecurityConfig":
        """Create development security config."""
        return cls(
            encryption_key="dev-key-change-in-production",
            session_secure=False,
            session_httponly=True,
            session_samesite="lax",
            csrf_enabled=True,
            rate_limit_enabled=False,
            hsts_enabled=False,
            csp_enabled=False,
            x_frame_options="SAMEORIGIN",
            cookie_secure=False,
            cookie_httponly=True,
            cookie_samesite="lax",
            log_sensitive_data=True,
            log_level="DEBUG",
            cors_allowed_origins=["*"],
        )


class SecurityHeaders:
    """Security headers middleware."""

    def __init__(self, config: SecurityConfig):
        self.config = config

    def get_headers(self) -> Dict[str, str]:
        """Get security headers for response."""
        headers = {}

        if self.config.hsts_enabled and self.config.session_secure:
            hsts = f"max-age={self.config.hsts_max_age}"
            if self.config.hsts_include_subdomains:
                hsts += "; includeSubDomains"
            if self.config.hsts_preload:
                hsts += "; preload"
            headers["Strict-Transport-Security"] = hsts

        if self.config.csp_enabled:
            headers["Content-Security-Policy"] = self.config.csp_policy

        headers["X-Frame-Options"] = self.config.x_frame_options
        headers["X-Content-Type-Options"] = self.config.x_content_type_options
        headers["X-XSS-Protection"] = self.config.x_xss_protection
        headers["Referrer-Policy"] = self.config.referrer_policy
        headers["Permissions-Policy"] = self.config.permissions_policy

        return headers

    def apply_to_response(self, response: Any) -> Any:
        """Apply security headers to response."""
        for key, value in self.get_headers().items():
            response.headers[key] = value
        return response


def generate_csrf_token(length: int = 32) -> str:
    """Generate a secure CSRF token."""
    return secrets.token_urlsafe(length)


def verify_csrf_token(token: str, expected: str) -> bool:
    """Verify CSRF token using constant-time comparison."""
    return hmac.compare_digest(token, expected)


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def hash_password(password: str, rounds: int = 12) -> str:
    """Hash password using bcrypt via passlib."""
    try:
        from passlib.hash import bcrypt
        return bcrypt.hash(password, rounds=rounds)
    except ImportError:
        # Fallback to PBKDF2
        salt = secrets.token_bytes(16)
        key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
        return f"pbkdf2_sha256$100000${salt.hex()}${key.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    try:
        from passlib.hash import bcrypt
        if hashed.startswith("$2b$") or hashed.startswith("$2y$") or hashed.startswith("$2a$"):
            return bcrypt.verify(password, hashed)
    except ImportError:
        pass

    # Fallback to PBKDF2
    if hashed.startswith("pbkdf2_sha256$"):
        try:
            _, rounds_str, salt_hex, key_hex = hashed.split("$")
            rounds = int(rounds_str)
            salt = bytes.fromhex(salt_hex)
            key = bytes.fromhex(key_hex)
            test_key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds)
            return hmac.compare_digest(key.hex(), test_key.hex())
        except Exception:
            return False

    return False


def constant_time_compare(val1: str, val2: str) -> bool:
    """Constant-time string comparison."""
    return hmac.compare_digest(val1, val2)


class RateLimiter:
    """In-memory rate limiter with sliding window."""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, List[float]] = {}
        self._lock = __import__("threading").Lock()

    def is_allowed(self, key: str) -> bool:
        """Check if request is allowed."""
        with self._lock:
            now = time.time()
            window_start = now - self.window_seconds

            if key not in self._requests:
                self._requests[key] = []

            # Remove old requests
            self._requests[key] = [t for t in self._requests[key] if t > window_start]

            if len(self._requests[key]) >= self.max_requests:
                return False

            self._requests[key].append(now)
            return True

    def get_remaining(self, key: str) -> int:
        """Get remaining requests in window."""
        with self._lock:
            now = time.time()
            window_start = now - self.window_seconds

            if key not in self._requests:
                return self.max_requests

            current = len([t for t in self._requests[key] if t > window_start])
            return max(0, self.max_requests - current)

    def get_reset_time(self, key: str) -> Optional[int]:
        """Get Unix timestamp when rate limit resets."""
        with self._lock:
            if key not in self._requests or not self._requests[key]:
                return None

            now = time.time()
            window_start = now - self.window_seconds
            valid_requests = [t for t in self._requests[key] if t > window_start]

            if not valid_requests:
                return None

            oldest = min(valid_requests)
            return int(oldest + self.window_seconds)

    def clear(self, key: str) -> None:
        """Clear rate limit for key."""
        with self._lock:
            self._requests.pop(key, None)


class Encryption:
    """Encryption utilities using AES-GCM."""

    def __init__(self, key: bytes):
        if len(key) not in (16, 24, 32):
            raise ValueError("Key must be 16, 24, or 32 bytes")
        self.key = key

    def encrypt(self, plaintext: str, associated_data: bytes = b"") -> str:
        """Encrypt plaintext."""
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError:
            raise ImportError("cryptography package required for encryption")

        aesgcm = AESGCM(self.key)
        nonce = secrets.token_bytes(12)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), associated_data)
        return (nonce + ciphertext).hex()

    def decrypt(self, ciphertext_hex: str, associated_data: bytes = b"") -> str:
        """Decrypt ciphertext."""
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError:
            raise ImportError("cryptography package required for encryption")

        aesgcm = AESGCM(self.key)
        data = bytes.fromhex(ciphertext_hex)
        nonce = data[:12]
        ciphertext = data[12:]
        plaintext = aesgcm.decrypt(nonce, ciphertext, associated_data)
        return plaintext.decode()


def sanitize_input(value: Any, allowed_types: tuple = (str, int, float, bool)) -> Any:
    """Sanitize input to prevent injection."""
    if isinstance(value, allowed_types):
        return value
    if isinstance(value, (list, tuple)):
        return [sanitize_input(v, allowed_types) for v in value]
    if isinstance(value, dict):
        return {k: sanitize_input(v, allowed_types) for k, v in value.items()}
    return str(value)


def validate_redirect_url(url: str, allowed_hosts: List[str]) -> bool:
    """Validate redirect URL is safe."""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)

        # Allow relative URLs
        if not parsed.netloc:
            return True

        # Check against allowed hosts
        return parsed.netloc in allowed_hosts
    except Exception:
        return False


def secure_filename(filename: str) -> str:
    """Sanitize filename for safe storage."""
    import re
    # Remove path components
    filename = filename.split("/")[-1].split("\\")[-1]
    # Remove dangerous characters
    filename = re.sub(r"[^\w\s.-]", "", filename)
    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit(".", 1) if "." in filename else (filename, "")
        filename = name[:255 - len(ext) - 1] + ("." + ext if ext else "")
    return filename


class ContentSecurityPolicy:
    """Content Security Policy builder."""

    def __init__(self):
        self._directives: Dict[str, List[str]] = {
            "default-src": ["'self'"],
        }

    def add(self, directive: str, *sources: str) -> "ContentSecurityPolicy":
        """Add sources to a directive."""
        if directive not in self._directives:
            self._directives[directive] = []
        self._directives[directive].extend(sources)
        return self

    def self(self, *directives: str) -> "ContentSecurityPolicy":
        """Add 'self' to directives."""
        for d in directives or ["default-src"]:
            self.add(d, "'self'")
        return self

    def inline_scripts(self) -> "ContentSecurityPolicy":
        """Allow inline scripts (not recommended for production)."""
        return self.add("script-src", "'unsafe-inline'")

    def inline_styles(self) -> "ContentSecurityPolicy":
        """Allow inline styles."""
        return self.add("style-src", "'unsafe-inline'")

    def eval(self) -> "ContentSecurityPolicy":
        """Allow eval() (not recommended)."""
        return self.add("script-src", "'unsafe-eval'")

    def https(self) -> "ContentSecurityPolicy":
        """Require HTTPS for all sources."""
        for directive in self._directives:
            self._directives[directive] = [
                s.replace("http:", "https:") if s.startswith("http:") else s
                for s in self._directives[directive]
            ]
        return self

    def build(self) -> str:
        """Build CSP header value."""
        parts = []
        for directive, sources in self._directives.items():
            parts.append(f"{directive} {' '.join(sources)}")
        return "; ".join(parts)

    @classmethod
    def strict(cls) -> "ContentSecurityPolicy":
        """Create strict CSP."""
        csp = cls().self()
        # Force HTTPS for all sources
        for directive in csp._directives:
            csp._directives[directive] = [
                s.replace("http:", "https:") if s.startswith("http:") else s
                for s in csp._directives[directive]
            ]
        # Add https: to default-src if not present
        if "default-src" in csp._directives and "https:" not in csp._directives["default-src"]:
            csp._directives["default-src"].append("https:")
        return csp

    @classmethod
    def basic(cls) -> "ContentSecurityPolicy":
        """Create basic CSP."""
        return cls().self("default-src", "script-src", "style-src", "img-src", "font-src", "connect-src")


__all__ = [
    "SecurityConfig",
    "SecurityHeaders",
    "generate_csrf_token",
    "verify_csrf_token",
    "generate_secure_token",
    "hash_password",
    "verify_password",
    "constant_time_compare",
    "RateLimiter",
    "Encryption",
    "sanitize_input",
    "validate_redirect_url",
    "secure_filename",
    "ContentSecurityPolicy",
]