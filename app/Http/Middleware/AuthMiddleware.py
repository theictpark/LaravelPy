"""Middleware for AuthMiddleware."""

from laravelpy_core import Middleware
from laravelpy_core import Request, Response


class AuthMiddleware(Middleware):
    """AuthMiddleware middleware."""

    def handle(self, request: Request, next: callable) -> Response:
        """Handle the incoming request."""
        # Before request
        response = next(request)
        # After request
        return response
