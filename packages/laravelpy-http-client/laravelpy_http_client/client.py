"""HTTP Client implementation with httpx backend."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from enum import Enum
import json
import logging

try:
    import httpx
except ImportError:
    httpx = None

from laravelpy_http_client.request import Request
from laravelpy_http_client.response import Response
from laravelpy_http_client.fake import HttpFake
from laravelpy_http_client.exceptions import (
    HttpClientError,
    HttpConnectionError,
    HttpTimeoutError,
    HttpTooManyRedirectsError,
)

logger = logging.getLogger(__name__)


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

    def send(self) -> Response:
        """Send the request and return the response."""
        return self.client._send(self)

    async def send_async(self) -> Response:
        """Send the request asynchronously and return the response."""
        return await self.client._send_async(self)


class HttpClient:
    """HTTP Client with fluent API similar to Laravel's HTTP Client."""

    def __init__(
        self,
        base_url: str = "",
        headers: dict[str, str] | None = None,
        timeout: float = 30.0,
        follow_redirects: bool = True,
        max_redirects: int = 20,
        verify_ssl: bool = True,
        fake: HttpFake | None = None,
    ):
        if httpx is None:
            raise RuntimeError("httpx package required for HttpClient. Install with: pip install httpx")

        self._base_url = base_url.rstrip("/")
        self._default_headers = headers or {}
        self._default_timeout = timeout
        self._default_follow_redirects = follow_redirects
        self._default_max_redirects = max_redirects
        self._verify_ssl = verify_ssl
        self._fake = fake
        self._client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

        # Interceptors
        self._request_interceptors: list[Callable] = []
        self._response_interceptors: list[Callable] = []

        # Pending request modifiers
        self._pending_modifiers: list[Callable[[PendingRequest], None]] = []

    @property
    def base_url(self) -> str:
        return self._base_url

    def with_base_url(self, base_url: str) -> "HttpClient":
        """Create a new client with a different base URL."""
        new_client = HttpClient(
            base_url=base_url,
            headers=self._default_headers.copy(),
            timeout=self._default_timeout,
            follow_redirects=self._default_follow_redirects,
            max_redirects=self._default_max_redirects,
            verify_ssl=self._verify_ssl,
            fake=self._fake,
        )
        new_client._request_interceptors = self._request_interceptors.copy()
        new_client._response_interceptors = self._response_interceptors.copy()
        new_client._pending_modifiers = self._pending_modifiers.copy()
        return new_client

    def with_headers(self, headers: dict[str, str]) -> "HttpClient":
        """Create a new client with additional default headers."""
        new_headers = self._default_headers.copy()
        new_headers.update(headers)
        return self.with_base_url(self._base_url).with_headers_raw(new_headers)

    def with_headers_raw(self, headers: dict[str, str]) -> "HttpClient":
        """Set default headers directly."""
        new_client = HttpClient(
            base_url=self._base_url,
            headers=headers,
            timeout=self._default_timeout,
            follow_redirects=self._default_follow_redirects,
            max_redirects=self._default_max_redirects,
            verify_ssl=self._verify_ssl,
            fake=self._fake,
        )
        new_client._request_interceptors = self._request_interceptors.copy()
        new_client._response_interceptors = self._response_interceptors.copy()
        new_client._pending_modifiers = self._pending_modifiers.copy()
        return new_client

    def with_header(self, key: str, value: str) -> "HttpClient":
        """Add a single default header."""
        new_headers = self._default_headers.copy()
        new_headers[key] = value
        return self.with_headers_raw(new_headers)

    def accept(self, content_type: str) -> "HttpClient":
        """Set default Accept header."""
        return self.with_header("Accept", content_type)

    def accept_json(self) -> "HttpClient":
        """Set default Accept: application/json."""
        return self.accept("application/json")

    def with_timeout(self, timeout: float) -> "HttpClient":
        """Create a new client with a different timeout."""
        return HttpClient(
            base_url=self._base_url,
            headers=self._default_headers.copy(),
            timeout=timeout,
            follow_redirects=self._default_follow_redirects,
            max_redirects=self._default_max_redirects,
            verify_ssl=self._verify_ssl,
            fake=self._fake,
        )

    def with_follow_redirects(self, follow: bool = True) -> "HttpClient":
        """Create a new client with different redirect following behavior."""
        return HttpClient(
            base_url=self._base_url,
            headers=self._default_headers.copy(),
            timeout=self._default_timeout,
            follow_redirects=follow,
            max_redirects=self._default_max_redirects,
            verify_ssl=self._verify_ssl,
            fake=self._fake,
        )

    def with_max_redirects(self, max_redirects: int) -> "HttpClient":
        """Create a new client with different max redirects."""
        return HttpClient(
            base_url=self._base_url,
            headers=self._default_headers.copy(),
            timeout=self._default_timeout,
            follow_redirects=self._default_follow_redirects,
            max_redirects=max_redirects,
            verify_ssl=self._verify_ssl,
            fake=self._fake,
        )

    def with_basic_auth(self, username: str, password: str) -> "HttpClient":
        """Create a new client with basic auth."""
        import base64
        credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
        return self.with_header("Authorization", f"Basic {credentials}")

    def with_bearer_token(self, token: str) -> "HttpClient":
        """Create a new client with bearer token."""
        return self.with_header("Authorization", f"Bearer {token}")

    def with_cookies(self, cookies: dict[str, str]) -> "HttpClient":
        """Create a new client with cookies."""
        cookie_header = "; ".join(f"{k}={v}" for k, v in cookies.items())
        return self.with_header("Cookie", cookie_header)

    def with_cookie(self, name: str, value: str) -> "HttpClient":
        """Create a new client with a single cookie."""
        return self.with_cookies({name: value})

    def with_request_interceptor(self, interceptor: Callable) -> "HttpClient":
        """Add a request interceptor."""
        new_client = self.with_base_url(self._base_url)
        new_client._request_interceptors.append(interceptor)
        return new_client

    def with_response_interceptor(self, interceptor: Callable) -> "HttpClient":
        """Add a response interceptor."""
        new_client = self.with_base_url(self._base_url)
        new_client._response_interceptors.append(interceptor)
        return new_client

    def _build_url(self, url: str) -> str:
        """Build full URL from base URL and path."""
        if url.startswith("http://") or url.startswith("https://"):
            return url
        if self._base_url:
            return f"{self._base_url}/{url.lstrip('/')}"
        return url

    def _create_pending_request(
        self,
        method: HttpMethod,
        url: str,
    ) -> PendingRequest:
        """Create a pending request with default settings."""
        pending = PendingRequest(
            client=self,
            method=method,
            url=self._build_url(url),
            headers=self._default_headers.copy(),
            timeout=self._default_timeout,
            follow_redirects=self._default_follow_redirects,
            max_redirects=self._default_max_redirects,
        )

        # Apply pending modifiers
        for modifier in self._pending_modifiers:
            modifier(pending)

        return pending

    def get(self, url: str) -> PendingRequest:
        """Create a GET request."""
        return self._create_pending_request(HttpMethod.GET, url)

    def post(self, url: str) -> PendingRequest:
        """Create a POST request."""
        return self._create_pending_request(HttpMethod.POST, url)

    def put(self, url: str) -> PendingRequest:
        """Create a PUT request."""
        return self._create_pending_request(HttpMethod.PUT, url)

    def patch(self, url: str) -> PendingRequest:
        """Create a PATCH request."""
        return self._create_pending_request(HttpMethod.PATCH, url)

    def delete(self, url: str) -> PendingRequest:
        """Create a DELETE request."""
        return self._create_pending_request(HttpMethod.DELETE, url)

    def head(self, url: str) -> PendingRequest:
        """Create a HEAD request."""
        return self._create_pending_request(HttpMethod.HEAD, url)

    def options(self, url: str) -> PendingRequest:
        """Create an OPTIONS request."""
        return self._create_pending_request(HttpMethod.OPTIONS, url)

    def send(self, request: Request) -> Response:
        """Send a Request object."""
        pending = self._create_pending_request(request.method, request.url)
        pending.headers.update(request.headers)
        pending.query_params.update(request.query_params)
        pending.body = request.body
        pending.json = request.json
        pending.files = request.files
        pending.timeout = request.timeout or pending.timeout
        pending.follow_redirects = request.follow_redirects
        pending.max_redirects = request.max_redirects
        pending.auth = request.auth
        pending.cookies.update(request.cookies)
        return self._send(pending)

    async def send_async(self, request: Request) -> Response:
        """Send a Request object asynchronously."""
        pending = self._create_pending_request(request.method, request.url)
        pending.headers.update(request.headers)
        pending.query_params.update(request.query_params)
        pending.body = request.body
        pending.json = request.json
        pending.files = request.files
        pending.timeout = request.timeout or pending.timeout
        pending.follow_redirects = request.follow_redirects
        pending.max_redirects = request.max_redirects
        pending.auth = request.auth
        pending.cookies.update(request.cookies)
        return await self._send_async(pending)

    def _get_client(self) -> httpx.Client:
        """Get or create the sync HTTP client."""
        if self._client is None:
            self._client = httpx.Client(
                follow_redirects=self._default_follow_redirects,
                max_redirects=self._default_max_redirects,
                verify=self._verify_ssl,
                timeout=self._default_timeout,
            )
        return self._client

    def _get_async_client(self) -> httpx.AsyncClient:
        """Get or create the async HTTP client."""
        if self._async_client is None:
            self._async_client = httpx.AsyncClient(
                follow_redirects=self._default_follow_redirects,
                max_redirects=self._default_max_redirects,
                verify=self._verify_ssl,
                timeout=self._default_timeout,
            )
        return self._async_client

    def _send(self, pending: PendingRequest) -> Response:
        """Send a pending request synchronously."""
        # Use fake if available
        if self._fake:
            return self._fake.handle_request(pending)

        # Run request interceptors
        for interceptor in self._request_interceptors:
            interceptor(pending)

        # Build request
        url = pending.url
        if pending.query_params:
            from urllib.parse import urlencode
            separator = "&" if "?" in url else "?"
            url = f"{url}{separator}{urlencode(pending.query_params)}"

        # Prepare body
        body = None
        if pending.json is not None:
            body = json.dumps(pending.json)
            if "Content-Type" not in pending.headers:
                pending.headers["Content-Type"] = "application/json"
        elif pending.files:
            # httpx handles multipart automatically
            body = pending.files
        elif pending.body is not None:
            body = pending.body

        # Prepare auth
        auth = None
        if pending.auth:
            auth = pending.auth

        # Prepare cookies
        cookies = pending.cookies if pending.cookies else None

        try:
            client = self._get_client()
            response = client.request(
                method=pending.method.value,
                url=url,
                headers=pending.headers,
                content=body,
                files=pending.files if pending.files and not pending.json else None,
                data=pending.body if pending.body and not pending.json and not pending.files else None,
                json=pending.json if pending.json else None,
                auth=auth,
                cookies=cookies,
                timeout=pending.timeout,
                follow_redirects=pending.follow_redirects,
            )

            # Create response object
            resp = Response(
                status_code=response.status_code,
                headers=dict(response.headers),
                content=response.content,
                text=response.text,
                url=str(response.url),
                request=pending,
            )

            # Run response interceptors
            for interceptor in self._response_interceptors:
                interceptor(resp)

            return resp

        except httpx.ConnectError as e:
            raise HttpConnectionError(f"Connection failed: {e}") from e
        except httpx.TimeoutException as e:
            raise HttpTimeoutError(f"Request timed out: {e}") from e
        except httpx.TooManyRedirects as e:
            raise HttpTooManyRedirectsError(f"Too many redirects: {e}") from e
        except httpx.HTTPError as e:
            raise HttpClientError(f"HTTP error: {e}") from e

    async def _send_async(self, pending: PendingRequest) -> Response:
        """Send a pending request asynchronously."""
        # Use fake if available
        if self._fake:
            return self._fake.handle_request(pending)

        # Run request interceptors
        for interceptor in self._request_interceptors:
            interceptor(pending)

        # Build request
        url = pending.url
        if pending.query_params:
            from urllib.parse import urlencode
            separator = "&" if "?" in url else "?"
            url = f"{url}{separator}{urlencode(pending.query_params)}"

        # Prepare body
        body = None
        if pending.json is not None:
            body = json.dumps(pending.json)
            if "Content-Type" not in pending.headers:
                pending.headers["Content-Type"] = "application/json"
        elif pending.files:
            body = pending.files
        elif pending.body is not None:
            body = pending.body

        # Prepare auth
        auth = None
        if pending.auth:
            auth = pending.auth

        # Prepare cookies
        cookies = pending.cookies if pending.cookies else None

        try:
            client = self._get_async_client()
            response = await client.request(
                method=pending.method.value,
                url=url,
                headers=pending.headers,
                content=body,
                files=pending.files if pending.files and not pending.json else None,
                data=pending.body if pending.body and not pending.json and not pending.files else None,
                json=pending.json if pending.json else None,
                auth=auth,
                cookies=cookies,
                timeout=pending.timeout,
                follow_redirects=pending.follow_redirects,
            )

            # Create response object
            resp = Response(
                status_code=response.status_code,
                headers=dict(response.headers),
                content=response.content,
                text=response.text,
                url=str(response.url),
                request=pending,
            )

            # Run response interceptors
            for interceptor in self._response_interceptors:
                interceptor(resp)

            return resp

        except httpx.ConnectError as e:
            raise HttpConnectionError(f"Connection failed: {e}") from e
        except httpx.TimeoutException as e:
            raise HttpTimeoutError(f"Request timed out: {e}") from e
        except httpx.TooManyRedirects as e:
            raise HttpTooManyRedirectsError(f"Too many redirects: {e}") from e
        except httpx.HTTPError as e:
            raise HttpClientError(f"HTTP error: {e}") from e

    def close(self) -> None:
        """Close the underlying HTTP clients."""
        if self._client:
            self._client.close()
            self._client = None
        if self._async_client:
            import asyncio
            asyncio.create_task(self._async_client.aclose())
            self._async_client = None

    async def aclose(self) -> None:
        """Asynchronously close the underlying HTTP clients."""
        if self._client:
            self._client.close()
            self._client = None
        if self._async_client:
            await self._async_client.aclose()
            self._async_client = None

    def fake(self) -> HttpFake:
        """Get a fake HTTP client for testing."""
        from laravelpy_http_client.fake import HttpFake
        self._fake = HttpFake()
        return self._fake

    def assert_sent(self, count: int | None = None, callback: Callable | None = None) -> None:
        """Assert that requests were sent (for testing with fake)."""
        if not self._fake:
            raise AssertionError("HTTP fake not enabled. Call HttpClient.fake() first.")
        self._fake.assert_sent(count, callback)

    def assert_not_sent(self, callback: Callable | None = None) -> None:
        """Assert that no requests were sent matching callback."""
        if not self._fake:
            raise AssertionError("HTTP fake not enabled. Call HttpClient.fake() first.")
        self._fake.assert_not_sent(callback)

    def reset_fake(self) -> None:
        """Reset the fake HTTP client."""
        if self._fake:
            self._fake.reset()


def create_client(
    base_url: str = "",
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
    follow_redirects: bool = True,
    max_redirects: int = 20,
    verify_ssl: bool = True,
) -> HttpClient:
    """Factory function to create an HttpClient."""
    return HttpClient(
        base_url=base_url,
        headers=headers,
        timeout=timeout,
        follow_redirects=follow_redirects,
        max_redirects=max_redirects,
        verify_ssl=verify_ssl,
    )