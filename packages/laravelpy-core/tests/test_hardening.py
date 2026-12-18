"""Tests for production hardening utilities."""

import secrets
import pytest
from laravelpy_core.hardening import (
    SecurityConfig,
    SecurityHeaders,
    generate_csrf_token,
    verify_csrf_token,
    generate_secure_token,
    hash_password,
    verify_password,
    constant_time_compare,
    RateLimiter,
    Encryption,
    sanitize_input,
    validate_redirect_url,
    secure_filename,
    ContentSecurityPolicy,
)


def test_security_config_production():
    """Test production security config."""
    config = SecurityConfig.production()
    assert config.session_secure is True
    assert config.csrf_enabled is True
    assert config.rate_limit_enabled is True
    assert config.hsts_enabled is True
    assert config.csp_enabled is True
    assert config.cookie_secure is True
    assert config.log_level == "WARNING"


def test_security_config_development():
    """Test development security config."""
    config = SecurityConfig.development()
    assert config.session_secure is False
    assert config.rate_limit_enabled is False
    assert config.hsts_enabled is False
    assert config.csp_enabled is False
    assert config.cookie_secure is False
    assert config.log_level == "DEBUG"


def test_csrf_token_generation():
    """Test CSRF token generation."""
    token = generate_csrf_token()
    assert len(token) > 20
    assert isinstance(token, str)

    # Test custom length
    token32 = generate_csrf_token(32)
    assert len(token32) >= 32


def test_csrf_token_verification():
    """Test CSRF token verification."""
    token = "test-token-123"
    assert verify_csrf_token(token, token) is True
    assert verify_csrf_token(token, "different") is False


def test_secure_token_generation():
    """Test secure token generation."""
    token = generate_secure_token()
    assert len(token) > 20
    assert isinstance(token, str)


def test_password_hashing():
    """Test password hashing and verification."""
    password = "test-password-123"

    # Test hashing
    hashed = hash_password(password)
    assert hashed != password
    assert len(hashed) > 20

    # Test verification
    assert verify_password(password, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_constant_time_compare():
    """Test constant-time comparison."""
    assert constant_time_compare("test", "test") is True
    assert constant_time_compare("test", "different") is False
    assert constant_time_compare("", "") is True


def test_rate_limiter():
    """Test rate limiter."""
    limiter = RateLimiter(max_requests=5, window_seconds=60)

    # First 5 requests allowed
    for i in range(5):
        assert limiter.is_allowed("test-key") is True

    # 6th request denied
    assert limiter.is_allowed("test-key") is False

    # Check remaining
    assert limiter.get_remaining("test-key") == 0

    # Different key has full allowance
    assert limiter.get_remaining("other-key") == 5

    # Clear and test again
    limiter.clear("test-key")
    assert limiter.is_allowed("test-key") is True


def test_encryption():
    """Test encryption/decryption."""
    try:
        key = secrets.token_bytes(32)
        encryption = Encryption(key)

        plaintext = "Hello, World!"
        encrypted = encryption.encrypt(plaintext)
        decrypted = encryption.decrypt(encrypted)

        assert decrypted == plaintext
        assert encrypted != plaintext
    except ImportError:
        pytest.skip("cryptography package not installed")


def test_encryption_with_associated_data():
    """Test encryption with associated data."""
    try:
        key = secrets.token_bytes(32)
        encryption = Encryption(key)

        plaintext = "Secret message"
        associated = b"user-id:123"
        encrypted = encryption.encrypt(plaintext, associated)
        decrypted = encryption.decrypt(encrypted, associated)

        assert decrypted == plaintext
    except ImportError:
        pytest.skip("cryptography package not installed")


def test_sanitize_input():
    """Test input sanitization."""
    # Allowed types pass through
    assert sanitize_input("string") == "string"
    assert sanitize_input(123) == 123
    assert sanitize_input(45.67) == 45.67
    assert sanitize_input(True) is True

    # Lists and dicts are sanitized recursively
    assert sanitize_input(["a", 1, True]) == ["a", 1, True]
    assert sanitize_input({"key": "value"}) == {"key": "value"}

    # Other types converted to string
    assert sanitize_input(set([1, 2])) == "{1, 2}"


def test_validate_redirect_url():
    """Test redirect URL validation."""
    allowed = ["example.com", "localhost:8000"]

    # Relative URLs allowed
    assert validate_redirect_url("/path", allowed) is True
    assert validate_redirect_url("/path?query=1", allowed) is True

    # Allowed hosts
    assert validate_redirect_url("https://example.com/path", allowed) is True
    assert validate_redirect_url("http://localhost:8000/path", allowed) is True

    # Disallowed hosts
    assert validate_redirect_url("https://evil.com/path", allowed) is False


def test_secure_filename():
    """Test filename sanitization."""
    # Normal filenames
    assert secure_filename("normal.txt") == "normal.txt"
    assert secure_filename("file-name.doc") == "file-name.doc"

    # Path traversal removed
    assert secure_filename("../../../etc/passwd") == "passwd"
    assert secure_filename("..\\windows\\system32") == "system32"

    # Dangerous characters removed
    assert secure_filename('file<script>.txt') == "filescript.txt"

    # Length limited
    long_name = "a" * 300 + ".txt"
    result = secure_filename(long_name)
    assert len(result) <= 255


def test_csp_builder():
    """Test Content Security Policy builder."""
    # Strict CSP
    csp = ContentSecurityPolicy.strict()
    policy = csp.build()
    assert "default-src 'self'" in policy
    assert "https:" in policy

    # Basic CSP
    csp = ContentSecurityPolicy.basic()
    policy = csp.build()
    assert "default-src 'self'" in policy
    assert "script-src 'self'" in policy

    # Custom CSP
    csp = ContentSecurityPolicy()
    csp.self("default-src", "script-src")
    csp.add("img-src", "data:", "https:")
    csp.inline_scripts()
    csp.inline_styles()
    policy = csp.build()
    assert "default-src 'self'" in policy
    assert "'unsafe-inline'" in policy


def test_security_headers():
    """Test security headers middleware."""
    config = SecurityConfig.production()
    headers_middleware = SecurityHeaders(config)
    headers = headers_middleware.get_headers()

    assert "Strict-Transport-Security" in headers
    assert "Content-Security-Policy" in headers
    assert "X-Frame-Options" in headers
    assert headers["X-Frame-Options"] == "SAMEORIGIN"
    assert headers["X-Content-Type-Options"] == "nosniff"


if __name__ == "__main__":
    test_security_config_production()
    test_security_config_development()
    test_csrf_token_generation()
    test_csrf_token_verification()
    test_secure_token_generation()
    test_password_hashing()
    test_constant_time_compare()
    test_rate_limiter()
    test_encryption()
    test_encryption_with_associated_data()
    test_sanitize_input()
    test_validate_redirect_url()
    test_secure_filename()
    test_csp_builder()
    test_security_headers()
    print("All hardening tests passed!")