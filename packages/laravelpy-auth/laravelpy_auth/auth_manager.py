"""LaravelPy Auth Manager."""

from __future__ import annotations

import sys
from typing import Any, Dict, List, Optional, Union

# Load core modules
from laravelpy_core.exceptions import AuthorizationException

from .user_provider import UserProvider
from .password_reset import PasswordResetBroker, PasswordConfirmation
from .email_verification import EmailVerificationBroker, MustVerifyEmail


class AuthManager:
    """
    LaravelPy Auth Manager.

    Manages multiple authentication guards and provides a unified interface
    for authentication, authorization, and session management.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._guards: Dict[str, Any] = {}
        self._user_providers: Dict[str, Any] = {}
        self._provider: Optional[UserProvider] = None
        self._defaults: Dict[str, Any] = {}
        self._password_reset_broker: Optional[PasswordResetBroker] = None
        self._email_verification_broker: Optional[EmailVerificationBroker] = None

    def extend(self, name: str, provider: Any) -> None:
        """Extend the auth manager with a custom user provider."""
        self._user_providers[name] = provider

        # If this is the first provider, set as default
        if self._provider is None:
            self._provider = provider

    def set_defaults(self, defaults: Dict[str, Any]) -> None:
        """Set default guard configuration."""
        self._defaults = defaults

    def set_user_provider(self, provider: UserProvider) -> None:
        """Set the default user provider."""
        self._provider = provider

    def user_provider(self, name: str = 'default') -> UserProvider:
        """
        Get the user provider.

        :param name: The provider name
        :return: User provider instance
        """
        if name in self._user_providers:
            return self._user_providers[name]

        if self._provider:
            return self._provider

        return UserProvider()

    def guard(self, name: str = 'web') -> Any:
        """
        Get or create an authentication guard.

        :param name: The guard name (e.g., 'web', 'api', 'admin')
        :return: Guard instance
        """
        if name in self._guards:
            return self._guards[name]

        # Determine guard configuration
        guard_config = self._defaults.get('guards', {}).get(name, {})
        guard_type = guard_config.get('driver', 'session')
        provider = guard_config.get('provider', 'users')

        # Create the appropriate guard
        if guard_type == 'session':
            from .session_guard import SessionGuard
            from .session import SessionManager

            session_manager = self._get_session_manager()
            guard = SessionGuard(self.app, session_manager, self.user_provider(provider))
            self._guards[name] = guard
            return guard

        elif guard_type == 'cookie':
            from .cookie_guard import CookieGuard
            from .session import SessionManager

            session_manager = self._get_session_manager()
            guard = CookieGuard(self.app, session_manager)
            self._guards[name] = guard
            return guard

        elif guard_type == 'token':
            from .token_guard import TokenGuard
            guard = TokenGuard(self.app)
            self._guards[name] = guard
            return guard

        else:
            # Default to session guard
            from .session_guard import SessionGuard
            from .session import SessionManager

            session_manager = self._get_session_manager()
            guard = SessionGuard(self.app, session_manager, self.user_provider(provider))
            self._guards[name] = guard
            return guard

    def _get_session_manager(self) -> SessionManager:
        """Get or create a session manager for the app."""
        if self.app is None:
            raise ValueError("Application instance is required")

        # Try to get session manager from app container
        try:
            sm = self.app.container.resolve(SessionManager)
            return sm
        except Exception:
            pass

        # Create a new one based on app config
        from .session import SessionManager as SM

        driver = self.app.config_get("session.driver", "file")
        session_manager = SM(self.app)
        return session_manager

    def authenticate(self, guard_name: str = 'web', credentials: Optional[Dict[str, str]] = None) -> Optional[Any]:
        """
        Attempt authentication with the given guard.

        :param guard_name: The guard to use
        :param credentials: Authentication credentials
        :return: Authenticated user or None
        """
        guard = self.guard(guard_name)

        if credentials:
            if guard.attempt(credentials):
                return guard.user
            return None

        # If no credentials, just check if user is already authenticated
        if guard.check:
            return guard.user

        return None

    def login(
        self,
        guard_name: str = 'web',
        id: Optional[int] = None,
        name: Optional[str] = None,
        provider: str = 'users',
    ) -> bool:
        """
        Log in a user with the given guard.

        :param guard_name: The guard to use
        :param id: User ID
        :param name: User name
        :param provider: User provider
        :return: True if login successful
        """
        guard = self.guard(guard_name)
        return guard.login(id, name)

    def logout(self, guard_name: str = 'web') -> bool:
        """
        Log out a user with the given guard.

        :param guard_name: The guard to use
        :return: True if logout successful
        """
        guard = self.guard(guard_name)
        return guard.logout()

    def check(self, guard_name: str = 'web') -> bool:
        """
        Check if user is authenticated with the given guard.

        :param guard_name: The guard to use
        :return: True if authenticated
        """
        guard = self.guard(guard_name)
        return guard.check

    def provider(self, name: str = 'users') -> Any:
        """Get a user provider by name."""
        return self.user_provider(name)

    def user(self, guard_name: str = 'web') -> Optional[Any]:
        """
        Get the authenticated user for the given guard.

        :param guard_name: The guard to use
        :return: Authenticated user or None
        """
        guard = self.guard(guard_name)
        return guard.user

    # Password Reset Methods
    def password_reset_broker(self) -> PasswordResetBroker:
        """Get or create the password reset broker."""
        if self._password_reset_broker is None:
            self._password_reset_broker = PasswordResetBroker(self.app, self.user_provider())
        return self._password_reset_broker

    def send_password_reset_link(self, email: str) -> str:
        """
        Send a password reset link to the user.

        :param email: User's email address
        :return: The generated token
        """
        broker = self.password_reset_broker()
        return broker.create_token(email)

    def reset_password(self, email: str, token: str, password: str, password_confirm: str) -> bool:
        """
        Reset the user's password.

        :param email: User's email address
        :param token: Password reset token
        :param password: New password
        :param password_confirm: Password confirmation
        :return: True if reset successful
        """
        broker = self.password_reset_broker()
        return broker.reset_password(email, token, password, password_confirm)

    def password_confirmation(self) -> PasswordConfirmation:
        """Get or create the password confirmation handler."""
        return PasswordConfirmation(self.app)

    # Email Verification Methods
    def email_verification_broker(self) -> EmailVerificationBroker:
        """Get or create the email verification broker."""
        if self._email_verification_broker is None:
            self._email_verification_broker = EmailVerificationBroker(self.app, self.user_provider())
        return self._email_verification_broker

    def send_email_verification_notification(self, email: str) -> str:
        """
        Send an email verification notification to the user.

        :param email: User's email address
        :return: The generated token
        """
        broker = self.email_verification_broker()
        return broker.create_token(email)

    def verify_email(self, email: str, token: str) -> bool:
        """
        Verify the user's email.

        :param email: User's email address
        :param token: Verification token
        :return: True if verification successful
        """
        broker = self.email_verification_broker()
        return broker.verify_email(email, token)

    def must_verify_email(self) -> MustVerifyEmail:
        """Create a new MustVerifyEmail instance."""
        return MustVerifyEmail()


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
        header = self.app.request.headers.get("Authorization", "") if self.app else ""
        if header.startswith("Bearer "):
            return header[7:]

        # Try to get token from query parameter
        query = self.app.request.query.get("token", "") if self.app else ""
        if query:
            return query

        # Try to get token from form data
        form = self.app.request.form.get("token", "") if self.app else ""
        if form:
            return form

        return None


# Convenience functions for LaravelPy-style usage
def auth_login(app: Any, guard_name: str = 'web', id: Optional[int] = None, name: Optional[str] = None) -> bool:
    """Log in a user."""
    from .auth_manager import AuthManager
    manager = AuthManager(app)
    return manager.login(guard_name, id, name)


def auth_logout(app: Any, guard_name: str = 'web') -> bool:
    """Log out the current user."""
    from .auth_manager import AuthManager
    manager = AuthManager(app)
    return manager.logout(guard_name)


def auth_check(app: Any, guard_name: str = 'web') -> bool:
    """Check if user is authenticated."""
    from .auth_manager import AuthManager
    manager = AuthManager(app)
    return manager.check(guard_name)


def auth_user(app: Any, guard_name: str = 'web') -> Optional[Any]:
    """Get the authenticated user."""
    from .auth_manager import AuthManager
    manager = AuthManager(app)
    return manager.user(guard_name)


def auth_attempt(app: Any, guard_name: str = 'web', credentials: Optional[Dict[str, str]] = None) -> Optional[Any]:
    """Attempt authentication."""
    from .auth_manager import AuthManager
    manager = AuthManager(app)
    return manager.authenticate(guard_name, credentials)