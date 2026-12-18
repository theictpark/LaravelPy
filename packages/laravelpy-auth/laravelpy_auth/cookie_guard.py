"""LaravelPy Cookie Authentication Guard."""
from __future__ import annotations

from typing import Any, Dict, Optional

from laravelpy_core.exceptions import NotFoundHttpException
from laravelpy_core.responses import JsonResponse
from .session import SessionManager, Session


class CookieGuard:
    """
    LaravelPy Cookie Authentication Guard.

    Handles authentication using a remember me cookie.
    """

    def __init__(self, app: Any, session_manager: SessionManager) -> None:
        self.app = app
        self.session = session_manager
        self._user: Optional[Any] = None
        self._logged_in_via_remember_me: bool = False

    @property
    def user(self) -> Optional[Any]:
        """Get the authenticated user, or None if not authenticated."""
        if self._user is not None:
            return self._user

        # Try to get the user from the session (remember me)
        user_data = self.session.get("remember_user")

        if user_data is None:
            return None

        # Check if user was logged in via remember me
        if isinstance(user_data, dict) and user_data.get("_via_remember_me"):
            self._logged_in_via_remember_me = True

        self._user = user_data
        return self._user

    @property
    def check(self) -> bool:
        """Check if there is an authenticated user."""
        return self.user is not None

    @property
    def via_remember(self) -> bool:
        """Check if the user was authenticated via remember me."""
        return self._logged_in_via_remember_me

    def viaRemember(self) -> bool:
        """Check if user was authenticated via remember me."""
        return self.via_remember

    def attempt(self, credentials: Dict[str, str]) -> bool:
        """
        Attempt to authenticate using remember me logic.

        :param credentials: A dictionary of credentials
        :return: True if authentication was successful
        """
        # In a full implementation, this would validate the remember me cookie
        # For now, check if we have a remember_user in session
        if self.session.check:
            self._user = self.session.user
            return True
        return False

    def login(self, id: int, name: Optional[str] = None) -> bool:
        """Log in a user via cookie/remember me."""
        user_data = {"id": id, "name": name} if name else {"id": id}
        # Set remember me flag and expiry (30 days)
        from datetime import datetime, timedelta
        user_data["_via_remember_me"] = True
        expiry = int((datetime.now() + timedelta(days=30)).timestamp())
        self.session.put("remember_user", user_data, ttl=expiry)
        self._user = user_data
        return True

    def logout(self) -> bool:
        """Log out the current user."""
        self.session.forget("remember_user")
        self._user = None
        self._logged_in_via_remember_me = False
        return True

    def logoutAndDestroy(self) -> bool:
        """Log out and destroy the session."""
        self.session.forget_everything()
        self.session.forget("remember_user")
        self._user = None
        self._logged_in_via_remember_me = False
        return True

    def refresh(self) -> bool:
        """Refresh the cookie-based authentication."""
        return True