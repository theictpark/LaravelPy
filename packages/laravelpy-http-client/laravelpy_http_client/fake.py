"""HTTP Fake for testing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable
from laravelpy_http_client.request import PendingRequest
from laravelpy_http_client.response import Response


@dataclass
class SentRequest:
    """Record of a sent request for testing."""
    request: PendingRequest
    response: Response | None = None
    exception: Exception | None = None


class HttpFake:
    """Fake HTTP client for testing."""

    def __init__(self):
        self._sent: list[SentRequest] = []
        self._responses: dict[str, Response | Exception] = {}
        self._default_response: Response | None = None
        self._default_exception: Exception | None = None
        self._sequence: list[Response | Exception] = []
        self._sequence_index = 0

    def handle_request(self, request: PendingRequest) -> Response:
        """Handle a request in fake mode."""
        sent = SentRequest(request=request)
        self._sent.append(sent)

        # Check for sequence response
        if self._sequence_index < len(self._sequence):
            response = self._sequence[self._sequence_index]
            self._sequence_index += 1
        # Check for URL-specific response
        elif request.url in self._responses:
            response = self._responses[request.url]
        # Check for method+URL response
        elif f"{request.method.value}:{request.url}" in self._responses:
            response = self._responses[f"{request.method.value}:{request.url}"]
        # Use default
        elif self._default_exception:
            response = self._default_exception
        elif self._default_response:
            response = self._default_response
        else:
            response = Response(status_code=200, text="OK")

        if isinstance(response, Exception):
            sent.exception = response
            raise response

        sent.response = response
        return response

    def assert_sent(self, count: int | None = None, callback: Callable | None = None) -> None:
        """Assert that requests were sent."""
        if count is not None:
            assert len(self._sent) == count, f"Expected {count} sent requests, got {len(self._sent)}"

        if callback:
            matches = [s for s in self._sent if callback(s.request)]
            assert len(matches) > 0, "No sent requests matched the callback"

    def assert_not_sent(self, callback: Callable | None = None) -> None:
        """Assert that no requests were sent matching callback."""
        if callback:
            matches = [s for s in self._sent if callback(s.request)]
            assert len(matches) == 0, f"Expected no matching sent requests, got {len(matches)}"
        else:
            assert len(self._sent) == 0, f"Expected no sent requests, got {len(self._sent)}"

    def assert_sent_to(self, url: str) -> None:
        """Assert that a request was sent to a specific URL."""
        for sent in self._sent:
            if sent.request.url == url or sent.request.url.endswith(url):
                return
        raise AssertionError(f"No request sent to {url}")

    def assert_sent_with_method(self, method: str) -> None:
        """Assert that a request was sent with a specific method."""
        for sent in self._sent:
            if sent.request.method.value.upper() == method.upper():
                return
        raise AssertionError(f"No request sent with method {method}")

    def assert_sent_with_header(self, header: str, value: str | None = None) -> None:
        """Assert that a request was sent with a specific header."""
        for sent in self._sent:
            if header in sent.request.headers:
                if value is None or sent.request.headers[header] == value:
                    return
        raise AssertionError(f"No request sent with header {header}")

    def assert_sent_with_json(self, json_data: dict) -> None:
        """Assert that a request was sent with specific JSON."""
        for sent in self._sent:
            if sent.request.json == json_data:
                return
        raise AssertionError(f"No request sent with JSON {json_data}")

    def get_sent(self) -> list[SentRequest]:
        """Get all sent requests."""
        return self._sent

    def reset(self) -> None:
        """Reset the fake."""
        self._sent.clear()
        self._responses.clear()
        self._default_response = None
        self._default_exception = None
        self._sequence.clear()
        self._sequence_index = 0

    # Response configuration methods

    def response(self, response: Response) -> "HttpFake":
        """Set default response for all requests."""
        self._default_response = response
        return self

    def exception(self, exception: Exception) -> "HttpFake":
        """Set default exception for all requests."""
        self._default_exception = exception
        return self

    def sequence(self, *responses: Response | Exception) -> "HttpFake":
        """Set a sequence of responses."""
        self._sequence = list(responses)
        self._sequence_index = 0
        return self

    def respond(self, url: str, response: Response | Exception) -> "HttpFake":
        """Set response for a specific URL."""
        self._responses[url] = response
        return self

    def get(self, url: str, response: Response | Exception) -> "HttpFake":
        """Set response for a GET request."""
        self._responses[f"GET:{url}"] = response
        return self

    def post(self, url: str, response: Response | Exception) -> "HttpFake":
        """Set response for a POST request."""
        self._responses[f"POST:{url}"] = response
        return self

    def put(self, url: str, response: Response | Exception) -> "HttpFake":
        """Set response for a PUT request."""
        self._responses[f"PUT:{url}"] = response
        return self

    def patch(self, url: str, response: Response | Exception) -> "HttpFake":
        """Set response for a PATCH request."""
        self._responses[f"PATCH:{url}"] = response
        return self

    def delete(self, url: str, response: Response | Exception) -> "HttpFake":
        """Set response for a DELETE request."""
        self._responses[f"DELETE:{url}"] = response
        return self


# Global fake instance
_http_fake: HttpFake | None = None


def get_http_fake() -> HttpFake:
    """Get the global HTTP fake instance."""
    global _http_fake
    if _http_fake is None:
        _http_fake = HttpFake()
    return _http_fake


def reset_http_fake() -> None:
    """Reset the global HTTP fake."""
    global _http_fake
    if _http_fake:
        _http_fake.reset()