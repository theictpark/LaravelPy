"""laravelpy-http-client: HTTP Client with full Laravel-style API."""

from laravelpy_http_client.client import HttpClient
from laravelpy_http_client.response import Response
from laravelpy_http_client.request import Request
from laravelpy_http_client.fake import HttpFake, get_http_fake, reset_http_fake
from laravelpy_http_client.exceptions import (
    HttpClientError,
    HttpConnectionError,
    HttpTimeoutError,
    HttpTooManyRedirectsError,
)

__all__ = [
    "HttpClient",
    "Response",
    "Request",
    "HttpFake",
    "get_http_fake",
    "reset_http_fake",
    "HttpClientError",
    "HttpConnectionError",
    "HttpTimeoutError",
    "HttpTooManyRedirectsError",
]

__version__ = "0.1.0"