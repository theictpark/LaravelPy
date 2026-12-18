"""LaravelPy Session Authentication Guard."""
from __future__ import annotations

from typing import Any, Dict, Optional

from laravelpy_core.exceptions import NotFoundHttpException
from laravelpy_core.responses import JsonResponse
from .session import SessionManager, Session


class SessionGuard:
    """
    LaravelPy Session Guard.

    Handles authentication using session-based storage.
    """

    def __init__(self, app: Any, session_manager: SessionManager, user_provider: Optional[Any] = None) -> None:
        self.app = app
        self.session = session_manager
        self._user: Optional[Any] = None
        self._user_provider = user_provider or self._default_user_provider()
        self._logged_in_via_remember_me: bool = False

    def _default_user_provider(self) -> Any:
        """Get the default user provider."""
        if self.app is not None:
            try:
                return self.app.make("auth.user.provider")
            except Exception:
                pass
        return None

    @property
    def user(self) -> Optional[Any]:
        """Get the authenticated user, or None if not authenticated."""
        if self._user is not None:
            return self._user

        # Try to get the user from the session
        user_key = self.app.config_get("auth.user.provider", "user") if self.app else "user"
        user_data = self.session.get(user_key)

        if user_data is None:
            return None

        # Check if user was logged in via remember me
        if isinstance(user_data, dict) and user_data.get("_via_remember_me"):
            self._logged_in_via_remember_me = True

        # Resolve the user using the user provider
        if self._user_provider:
            self._user = self._user_provider.retrieve_by_id(user_data.get("id")) if isinstance(user_data, dict) else None
        else:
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
        """Check if the user was authenticated via remember me cookie."""
        return self.via_remember

    def attempt(self, credentials: Dict[str, str], callback: Optional[callable] = None) -> bool:
        """
        Attempt to authenticate a user using the given credentials.

        :param credentials: A dictionary of credentials (e.g., ['email' => 'value'])
        :param callback: An optional callback function
        :return: True if authentication was successful
        """
        # Find user by credentials using the user provider
        if self._user_provider:
            user = self._user_provider.retrieve_by_credentials(credentials)
        else:
            # Simplified: just set session user if credentials provided
            email = credentials.get("email", "")
            password = credentials.get("password", "")
            if email and password:
                # In a real implementation, verify credentials against user store
                user = {"id": 1, "email": email, "name": "Test User"}
                self.login(user["id"], user.get("name"), remember=True)
                self._user = user
                return True
            return False

        if user is not None:
            self.login(user.get("id") if isinstance(user, dict) else user.id,
                       user.get("name") if isinstance(user, dict) else user.name,
                       remember=user.get("_via_remember_me", False) if isinstance(user, dict) else False)
            self._user = user
            return True

        return False

    def login(self, id: int, name: Optional[str] = None, remember: bool = False) -> bool:
        """
        Log in a user by ID.

        :param id: The user's primary key
        :param name: The user's name (optional)
        :param remember: Whether to set the remember me cookie
        :return: True if the user was logged in
        """
        user_data = {"id": id, "name": name} if name else {"id": id}
        if remember:
            user_data["_via_remember_me"] = True
            # Set session with expiry (remember me typically lasts 30 days)
            from datetime import datetime, timedelta
            expiry = int((datetime.now() + timedelta(days=30)).timestamp())
            self.session.put("user", user_data, ttl=expiry)
        else:
            self.session.put("user", user_data)
        self._user = user_data
        return True

    def login_by_user(self, user: Any) -> bool:
        """
        Log in a user by user object/instance.

        :param user: User object or dictionary
        :return: True if login successful
        """
        if isinstance(user, dict):
            user_data = {"id": user.get("id"), "name": user.get("name")}
        else:
            user_data = {"id": getattr(user, "id", None), "name": getattr(user, "name", None)}
        self.session.put("user", user_data)
        self._user = user_data
        return True

    def logout(self) -> bool:
        """Log out the current user."""
        self.session.forget("user")
        self._user = None
        self._logged_in_via_remember_me = False
        return True

    def refresh(self) -> bool:
        """Refresh the session for the authenticated user."""
        # In a full implementation, this would update the last_activity timestamp
        return True


# Convenience functions for LaravelPy-style usage
def auth_login(app: Any, session_manager: SessionManager, id: int, name: Optional[str] = None) -> bool:
    """Log in a user."""
    guard = SessionGuard(app, session_manager)
    return guard.login(id, name)


def auth_logout(app: Any, session_manager: SessionManager) -> bool:
    """Log out the current user."""
    guard = SessionGuard(app, session_manager)
    return guard.logout()


def auth_check(app: Any, session_manager: SessionManager) -> bool:
    """Check if user is authenticated."""
    guard = SessionGuard(app, session_manager)
    return guard.check


def auth_user(app: Any, session_manager: SessionManager) -> Optional[Any]:
    """Get the authenticated user."""
    guard = SessionGuard(app, session_manager)
    return guard.user