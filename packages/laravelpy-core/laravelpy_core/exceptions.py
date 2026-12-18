"""LaravelPy Exception classes."""

from __future__ import annotations

from typing import Any, Dict, Optional, Union


class HttpException(Exception):
    """
    LaravelPy HttpException class.

    Base class for HTTP exceptions (4xx, 5xx).
    """

    def __init__(
        self,
        status_code: int,
        message: str = "",
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.headers = headers or {}

    def to_response(self) -> "Response":
        """Convert to a Response object."""
        from .responses import JsonResponse

        return JsonResponse(
            {"error": self.message, "status": self.status_code},
            status=self.status_code,
        )


class NotFoundHttpException(HttpException):
    """404 Not Found exception."""

    def __init__(self, message: str = "Not Found") -> None:
        super().__init__(status_code=404, message=message)


class MethodNotAllowedHttpException(HttpException):
    """405 Method Not Allowed exception."""

    def __init__(self, message: str = "Method Not Allowed", allowed: Optional[List[str]] = None) -> None:
        super().__init__(status_code=405, message=message)
        self.allowed = allowed or []


class ValidationException(Exception):
    """
    LaravelPy ValidationException class.

    Raised when form validation fails.
    """

    def __init__(
        self,
        message: str = "Validation failed",
        errors: Optional[Dict[str, list]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.errors = errors or {}

    def to_response(self) -> "Response":
        """Convert to a Response object."""
        from .responses import JsonResponse

        return JsonResponse(
            {"errors": self.errors, "message": self.message},
            status=422,
        )


class AuthException(HttpException):
    """Authentication exception."""

    def __init__(self, message: str = "Unauthenticated") -> None:
        super().__init__(status_code=401, message=message)


class AuthorizationException(HttpException):
    """Authorization exception."""

    def __init__(self, message: str = "Unauthorized") -> None:
        super().__init__(status_code=403, message=message)


class NotAcceptableException(HttpException):
    """406 Not Acceptable exception."""

    def __init__(self, message: str = "Not Acceptable") -> None:
        super().__init__(status_code=406, message=message)


class UnprocessableEntityException(HttpException):
    """422 Unprocessable Entity exception."""

    def __init__(self, message: str = "Unprocessable Entity") -> None:
        super().__init__(status_code=422, message=message)


class TooManyRequestsException(HttpException):
    """429 Too Many Requests exception."""

    def __init__(self, message: str = "Too Many Requests", retry_after: Optional[int] = None) -> None:
        super().__init__(status_code=429, message=message)
        self.retry_after = retry_after