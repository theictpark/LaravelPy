"""HTTP Client exceptions."""

from __future__ import annotations


class HttpClientError(Exception):
    """Base exception for HTTP client errors."""
    pass


class HttpConnectionError(HttpClientError):
    """Raised when a connection cannot be established."""
    pass


class HttpTimeoutError(HttpClientError):
    """Raised when a request times out."""
    pass


class HttpTooManyRedirectsError(HttpClientError):
    """Raised when too many redirects are encountered."""
    pass


class HttpStatusError(HttpClientError):
    """Raised when a response has an error status code."""

    def __init__(self, status_code: int, message: str = ""):
        self.status_code = status_code
        super().__init__(f"HTTP {status_code}: {message}")


class HttpClientError4xx(HttpStatusError):
    """Base class for 4xx client errors."""
    pass


class HttpBadRequestError(HttpClientError4xx):
    """400 Bad Request."""
    def __init__(self, message: str = "Bad Request"):
        super().__init__(400, message)


class HttpUnauthorizedError(HttpClientError4xx):
    """401 Unauthorized."""
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(401, message)


class HttpForbiddenError(HttpClientError4xx):
    """403 Forbidden."""
    def __init__(self, message: str = "Forbidden"):
        super().__init__(403, message)


class HttpNotFoundError(HttpClientError4xx):
    """404 Not Found."""
    def __init__(self, message: str = "Not Found"):
        super().__init__(404, message)


class HttpMethodNotAllowedError(HttpClientError4xx):
    """405 Method Not Allowed."""
    def __init__(self, message: str = "Method Not Allowed"):
        super().__init__(405, message)


class HttpUnprocessableEntityError(HttpClientError4xx):
    """422 Unprocessable Entity."""
    def __init__(self, message: str = "Unprocessable Entity"):
        super().__init__(422, message)


class HttpTooManyRequestsError(HttpClientError4xx):
    """429 Too Many Requests."""
    def __init__(self, message: str = "Too Many Requests"):
        super().__init__(429, message)


class HttpServerError5xx(HttpStatusError):
    """Base class for 5xx server errors."""
    pass


class HttpInternalServerError(HttpServerError5xx):
    """500 Internal Server Error."""
    def __init__(self, message: str = "Internal Server Error"):
        super().__init__(500, message)


class HttpNotImplementedError(HttpServerError5xx):
    """501 Not Implemented."""
    def __init__(self, message: str = "Not Implemented"):
        super().__init__(501, message)


class HttpBadGatewayError(HttpServerError5xx):
    """502 Bad Gateway."""
    def __init__(self, message: str = "Bad Gateway"):
        super().__init__(502, message)


class HttpServiceUnavailableError(HttpServerError5xx):
    """503 Service Unavailable."""
    def __init__(self, message: str = "Service Unavailable"):
        super().__init__(503, message)


class HttpGatewayTimeoutError(HttpServerError5xx):
    """504 Gateway Timeout."""
    def __init__(self, message: str = "Gateway Timeout"):
        super().__init__(504, message)


__all__ = [
    "HttpClientError",
    "HttpConnectionError",
    "HttpTimeoutError",
    "HttpTooManyRedirectsError",
    "HttpStatusError",
    "HttpClientError4xx",
    "HttpBadRequestError",
    "HttpUnauthorizedError",
    "HttpForbiddenError",
    "HttpNotFoundError",
    "HttpMethodNotAllowedError",
    "HttpUnprocessableEntityError",
    "HttpTooManyRequestsError",
    "HttpServerError5xx",
    "HttpInternalServerError",
    "HttpNotImplementedError",
    "HttpBadGatewayError",
    "HttpServiceUnavailableError",
    "HttpGatewayTimeoutError",
]