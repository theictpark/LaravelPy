"""HTTP Response class."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import json

from laravelpy_http_client.request import PendingRequest


@dataclass
class Response:
    """HTTP Response with helper methods."""

    status_code: int
    headers: dict[str, str] = field(default_factory=dict)
    content: bytes = b""
    text: str = ""
    url: str = ""
    request: PendingRequest | None = None

    def ok(self) -> bool:
        """Check if response is successful (2xx)."""
        return 200 <= self.status_code < 300

    def successful(self) -> bool:
        """Alias for ok()."""
        return self.ok()

    def failed(self) -> bool:
        """Check if response failed (4xx, 5xx)."""
        return self.status_code >= 400

    def client_error(self) -> bool:
        """Check if response is a client error (4xx)."""
        return 400 <= self.status_code < 500

    def server_error(self) -> bool:
        """Check if response is a server error (5xx)."""
        return 500 <= self.status_code < 600

    def redirect(self) -> bool:
        """Check if response is a redirect (3xx)."""
        return 300 <= self.status_code < 400

    def throw(self) -> "Response":
        """Throw an exception if the response failed."""
        if self.failed():
            raise Exception(f"HTTP {self.status_code}: {self.text}")
        return self

    def json(self) -> Any:
        """Parse response as JSON."""
        if not self.content:
            return None
        return json.loads(self.text)

    def body(self) -> str:
        """Get response body as string."""
        return self.text

    def collect(self) -> "Collection":
        """Convert JSON response to a Collection."""
        from laravelpy_collections import Collection
        return Collection(self.json())

    def object(self) -> Any:
        """Parse response as JSON object."""
        return self.json()

    def header(self, name: str, default: str | None = None) -> str | None:
        """Get a response header."""
        return self.headers.get(name, default)

    def headers_dict(self) -> dict[str, str]:
        """Get all headers as dict."""
        return self.headers

    def cookie(self, name: str) -> str | None:
        """Get a cookie from the response."""
        set_cookie = self.headers.get("Set-Cookie", "")
        for cookie in set_cookie.split(";"):
            cookie = cookie.strip()
            if cookie.startswith(f"{name}="):
                return cookie.split("=", 1)[1]
        return None

    def cookies(self) -> dict[str, str]:
        """Get all cookies from the response."""
        cookies = {}
        set_cookie = self.headers.get("Set-Cookie", "")
        for cookie in set_cookie.split(";"):
            cookie = cookie.strip()
            if "=" in cookie:
                key, value = cookie.split("=", 1)
                cookies[key] = value
        return cookies

    def to_dict(self) -> dict:
        """Convert response to dictionary."""
        return {
            "status_code": self.status_code,
            "headers": self.headers,
            "content": self.content.decode("utf-8", errors="replace") if self.content else "",
            "url": self.url,
        }

    def __bool__(self) -> bool:
        """Allow using response in boolean context (returns ok())."""
        return self.ok()

    def __getitem__(self, key: str) -> Any:
        """Allow dictionary-style access to JSON response."""
        return self.json()[key]

    def __contains__(self, key: str) -> bool:
        """Check if key exists in JSON response."""
        return key in self.json()