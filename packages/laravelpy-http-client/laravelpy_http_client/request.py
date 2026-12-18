"""HTTP Request class."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from enum import Enum


class HttpMethod(Enum):
    """HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


@dataclass
class Request:
    """HTTP Request object."""
    method: HttpMethod
    url: str
    headers: dict[str, str] = field(default_factory=dict)
    query_params: dict[str, Any] = field(default_factory=dict)
    body: Any = None
    json: Any = None
    files: dict[str, Any] | None = None
    timeout: float | None = None
    follow_redirects: bool = True
    max_redirects: int = 20
    auth: tuple[str, str] | None = None
    cookies: dict[str, str] = field(default_factory=dict)

    def with_headers(self, headers: dict[str, str]) -> "Request":
        """Add headers."""
        self.headers.update(headers)
        return self

    def with_header(self, key: str, value: str) -> "Request":
        """Add a single header."""
        self.headers[key] = value
        return self

    def accept(self, content_type: str) -> "Request":
        """Set Accept header."""
        self.headers["Accept"] = content_type
        return self

    def accept_json(self) -> "Request":
        """Set Accept: application/json."""
        return self.accept("application/json")

    def content_type(self, content_type: str) -> "Request":
        """Set Content-Type header."""
        self.headers["Content-Type"] = content_type
        return self

    def with_query_params(self, params: dict[str, Any]) -> "Request":
        """Add query parameters."""
        self.query_params.update(params)
        return self

    def with_query_param(self, key: str, value: Any) -> "Request":
        """Add a single query parameter."""
        self.query_params[key] = value
        return self

    def with_body(self, body: Any) -> "Request":
        """Set request body."""
        self.body = body
        return self

    def with_json(self, data: Any) -> "Request":
        """Set JSON body."""
        self.json = data
        return self

    def with_files(self, files: dict[str, Any]) -> "Request":
        """Set files for multipart upload."""
        self.files = files
        return self

    def with_timeout(self, timeout: float) -> "Request":
        """Set request timeout."""
        self.timeout = timeout
        return self

    def with_follow_redirects(self, follow: bool = True) -> "Request":
        """Set whether to follow redirects."""
        self.follow_redirects = follow
        return self

    def with_basic_auth(self, username: str, password: str) -> "Request":
        """Set basic authentication."""
        import base64
        credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
        self.headers["Authorization"] = f"Basic {credentials}"
        return self

    def with_bearer_token(self, token: str) -> "Request":
        """Set bearer token."""
        self.headers["Authorization"] = f"Bearer {token}"
        return self

    def with_cookies(self, cookies: dict[str, str]) -> "Request":
        """Set cookies."""
        self.cookies.update(cookies)
        return self


@dataclass
class PendingRequest:
    """A pending HTTP request that can be modified before sending."""
    client: "HttpClient"
    method: HttpMethod
    url: str
    headers: dict[str, str] = field(default_factory=dict)
    query_params: dict[str, Any] = field(default_factory=dict)
    body: Any = None
    json: Any = None
    files: dict[str, Any] | None = None
    timeout: float | None = None
    follow_redirects: bool = True
    max_redirects: int = 20
    auth: tuple[str, str] | None = None
    cookies: dict[str, str] = field(default_factory=dict)

    def with_headers(self, headers: dict[str, str]) -> "PendingRequest":
        """Add headers to the request."""
        self.headers.update(headers)
        return self

    def with_header(self, key: str, value: str) -> "PendingRequest":
        """Add a single header."""
        self.headers[key] = value
        return self

    def accept(self, content_type: str) -> "PendingRequest":
        """Set Accept header."""
        self.headers["Accept"] = content_type
        return self

    def accept_json(self) -> "PendingRequest":
        """Set Accept: application/json."""
        return self.accept("application/json")

    def content_type(self, content_type: str) -> "PendingRequest":
        """Set Content-Type header."""
        self.headers["Content-Type"] = content_type
        return self

    def as_json(self) -> "PendingRequest":
        """Set Content-Type: application/json."""
        return self.content_type("application/json")

    def as_form(self) -> "PendingRequest":
        """Set Content-Type: application/x-www-form-urlencoded."""
        return self.content_type("application/x-www-form-urlencoded")

    def as_multipart(self) -> "PendingRequest":
        """Set Content-Type: multipart/form-data."""
        return self.content_type("multipart/form-data")

    def with_query_params(self, params: dict[str, Any]) -> "PendingRequest":
        """Add query parameters."""
        self.query_params.update(params)
        return self

    def with_query_param(self, key: str, value: Any) -> "PendingRequest":
        """Add a single query parameter."""
        self.query_params[key] = value
        return self

    def with_body(self, body: Any) -> "PendingRequest":
        """Set request body."""
        self.body = body
        return self

    def with_json(self, data: Any) -> "PendingRequest":
        """Set JSON body."""
        self.json = data
        return self

    def with_files(self, files: dict[str, Any]) -> "PendingRequest":
        """Set files for multipart upload."""
        self.files = files
        return self

    def with_file(self, name: str, file: Any) -> "PendingRequest":
        """Add a file for multipart upload."""
        if self.files is None:
            self.files = {}
        self.files[name] = file
        return self

    def with_timeout(self, timeout: float) -> "PendingRequest":
        """Set request timeout in seconds."""
        self.timeout = timeout
        return self

    def with_follow_redirects(self, follow: bool = True) -> "PendingRequest":
        """Set whether to follow redirects."""
        self.follow_redirects = follow
        return self

    def with_max_redirects(self, max_redirects: int) -> "PendingRequest":
        """Set maximum number of redirects."""
        self.max_redirects = max_redirects
        return self

    def with_basic_auth(self, username: str, password: str) -> "PendingRequest":
        """Set basic authentication."""
        self.auth = (username, password)
        return self

    def with_bearer_token(self, token: str) -> "PendingRequest":
        """Set bearer token authentication."""
        self.headers["Authorization"] = f"Bearer {token}"
        return self

    def with_cookies(self, cookies: dict[str, str]) -> "PendingRequest":
        """Set cookies."""
        self.cookies.update(cookies)
        return self

    def with_cookie(self, name: str, value: str) -> "PendingRequest":
        """Set a single cookie."""
        self.cookies[name] = value
        return self

    def send(self) -> "Response":
        """Send the request and return the response."""
        return self.client._send(self)

    async def send_async(self) -> "Response":
        """Send the request asynchronously and return the response."""
        return await self.client._send_async(self)