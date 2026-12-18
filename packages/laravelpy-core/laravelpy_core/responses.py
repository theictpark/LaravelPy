"""LaravelPy Response classes."""

from __future__ import annotations

from typing import Any, Dict, Optional, Union


class Response:
    """
    LaravelPy Response class.

    Represents an HTTP response that can be sent to the client.
    """

    def __init__(
        self,
        content: Union[str, bytes, Dict, None] = None,
        status: int = 200,
        headers: Optional[Dict[str, str]] = None,
        mimetype: str = "text/html",
    ) -> None:
        self.content = content if content is not None else ""
        self.status = status
        self.headers: Dict[str, str] = headers or {}
        self.mimetype = mimetype

        # Set default content type if not set
        if "Content-Type" not in self.headers:
            self.headers["Content-Type"] = f"{mimetype}; charset=utf-8"

    def __str__(self) -> str:
        """String representation of the response."""
        body = self.content if isinstance(self.content, str) else self.content.decode("utf-8", errors="replace")
        return f"Response [{self.status}]\n{body}"

    def __bytes__(self) -> bytes:
        """Bytes representation."""
        if isinstance(self.content, str):
            return self.content.encode("utf-8")
        return self.content if isinstance(self.content, bytes) else str(self.content).encode("utf-8")

    def set_cookie(
        self,
        name: str,
        value: str,
        expires: Optional[str] = None,
        max_age: Optional[int] = None,
        domain: Optional[str] = None,
        path: str = "/",
        secure: bool = False,
        http_only: bool = False,
    ) -> "Response":
        """Set a cookie on the response."""
        cookie_parts = [f"{name}={value}"]
        if expires:
            cookie_parts.append(f"Expires={expires}")
        if max_age is not None:
            cookie_parts.append(f"Max-Age={max_age}")
        if domain:
            cookie_parts.append(f"Domain={domain}")
        cookie_parts.append(f"Path={path}")
        if secure:
            cookie_parts.append("Secure")
        if http_only:
            cookie_parts.append("HttpOnly")
        self.headers["Set-Cookie"] = "; ".join(cookie_parts)
        return self

    def json(self, data: Any, status: int = 200, **kwargs: Any) -> "JsonResponse":
        """Convert to JSON response."""
        return JsonResponse(data, status, **kwargs)


class JsonResponse(Response):
    """
    LaravelPy JsonResponse class.

    Represents a JSON HTTP response.
    """

    def __init__(
        self,
        data: Any,
        status: int = 200,
        headers: Optional[Dict[str, str]] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            content=data,
            status=status,
            headers=headers,
            mimetype="application/json",
        )
        # Ensure content is JSON-serializable dict/structure
        import json
        if not isinstance(self.content, str):
            self.content = json.dumps(self.content)


class RedirectResponse(Response):
    """
    LaravelPy RedirectResponse class.

    Represents an HTTP redirect response.
    """

    def __init__(
        self,
        location: str,
        status: int = 302,
        headers: Optional[Dict[str, str]] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            content="",
            status=status,
            headers=headers,
            mimetype="text/html",
        )
        self.headers["Location"] = location


class StreamedResponse(Response):
    """
    LaravelPy StreamedResponse class.

    Represents a streamed HTTP response.
    """

    def __init__(
        self,
        content: Any,
        status: int = 200,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            content=content,
            status=status,
            **kwargs,
        )


class DownloadResponse(Response):
    """
    LaravelPy DownloadResponse class.

    Represents a file download response.
    """

    def __init__(
        self,
        path: str,
        filename: Optional[str] = None,
        status: int = 200,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            content="",
            status=status,
            **kwargs,
        )
        self.path = path
        self.filename = filename or path.split("/")[-1]

        # Set content-disposition header
        import urllib.parse
        disp_filename = urllib.parse.quote(self.filename) if self.filename else ""
        self.headers["Content-Disposition"] = f"attachment; filename={disp_filename}"


class BinaryResponse(Response):
    """
    LaravelPy BinaryResponse class.

    Represents a binary HTTP response.
    """

    def __init__(
        self,
        content: bytes,
        mime_type: str = "application/octet-stream",
        status: int = 200,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            content=content,
            status=status,
            mimetype=mime_type,
        )


class ErrorResponse(Response):
    """
    LaravelPy ErrorResponse class.

    Represents an error response (4xx, 5xx).
    """

    def __init__(
        self,
        message: str,
        status: int,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            content=message,
            status=status,
            **kwargs,
        )