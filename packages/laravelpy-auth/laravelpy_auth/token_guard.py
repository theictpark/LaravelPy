"""LaravelPy Token Authentication Guard."""

from __future__ import annotations

import sys
from typing import Any, Dict, Optional

# Load core modules
sys.path.insert(0, r'D:\Python\LaravelPy\packages\laravelpy-core')

import importlib.util
spec = importlib.util.spec_from_file_location('laravelpy_exceptions', r'D:\Python\LaravelPy\packages\laravelpy-core\exceptions.py')
ex_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex_mod)
NotFoundHttpException = ex_mod.NotFoundHttpException


class TokenGuard:
    """
    LaravelPy Token Authentication Guard.

    Handles authentication using API tokens.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._user: Optional[Any] = None

    @property
    def user(self) -> Optional[Any]:
        """Get the authenticated user, or None if not authenticated."""
        if self._user is not None:
            return self._user

        # Try to get the user from the token
        token = self._get_token()

        if token is None:
            return None

        # Resolve the user using the user provider
        provider = self.app.make('auth.user.provider') if self.app else None
        if provider:
            self._user = provider.retrieve_by_token(token)
        else:
            # Fallback: return token data as user
            self._user = {"id": 1, "email": f"token:{token}"}

        return self._user

    @property
    def check(self) -> bool:
        """Check if there is an authenticated user."""
        return self.user is not None

    def attempt(self, credentials: Dict[str, str]) -> bool:
        """
        Attempt to authenticate using token credentials.

        :param credentials: A dictionary with 'token' key
        :return: True if authentication was successful
        """
        token = credentials.get("token", "")
        if not token:
            return False

        user = self.user
        if user is not None:
            self._user = user
            return True

        return False

    def login(self, id: int, name: Optional[str] = None) -> bool:
        """Log in a user via token."""
        user_data = {"id": id, "name": name} if name else {"id": id}
        self._user = user_data
        return True

    def logout(self) -> bool:
        """Log out the current user."""
        self._user = None
        return True

    def refresh(self) -> bool:
        """Refresh the token-based authentication."""
        return True

    def viaRemember(self) -> bool:
        """Check if user was authenticated via remember me."""
        return False

    def _get_token(self) -> Optional[str]:
        """Extract the API token from the request."""
        # Try to get token from header
        if self.app and hasattr(self.app, 'request'):
            header = self.app.request.headers.get("Authorization", "")
            if header.startswith("Bearer "):
                return header[7:]

            # Try to get token from query parameter
            query = self.app.request.query.get("token", "")
            if query:
                return query

            # Try to get token from form data
            form = self.app.request.form.get("token", "")
            if form:
                return form

        return None