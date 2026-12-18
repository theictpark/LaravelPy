"""LaravelPy Password Reset."""

from __future__ import annotations

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, List
from dataclasses import dataclass, field


@dataclass
class PasswordResetToken:
    """Represents a password reset token."""
    email: str
    token: str
    created_at: datetime
    expires_at: datetime

    def is_expired(self) -> bool:
        """Check if the token has expired."""
        return datetime.now() > self.expires_at


class PasswordResetBroker:
    """
    LaravelPy Password Reset Broker.

    Handles password reset token creation, validation, and password updates.
    """

    def __init__(self, app: Any = None, user_provider: Any = None) -> None:
        self.app = app
        self.user_provider = user_provider
        self._tokens: Dict[str, PasswordResetToken] = {}
        self.expire_minutes: int = 60  # Default 60 minutes

    def create_token(self, email: str) -> str:
        """
        Create a password reset token for the given email.

        :param email: User's email address
        :return: The generated token
        """
        # Generate a secure random token
        token = secrets.token_urlsafe(32)

        # Hash the token for storage
        token_hash = self._hash_token(token)

        # Create token record
        now = datetime.now()
        expires_at = now + timedelta(minutes=self.expire_minutes)

        reset_token = PasswordResetToken(
            email=email,
            token=token_hash,
            created_at=now,
            expires_at=expires_at
        )

        # Store token (keyed by email for easy lookup)
        self._tokens[email] = reset_token

        return token

    def get_token(self, email: str) -> Optional[PasswordResetToken]:
        """
        Get the password reset token for the given email.

        :param email: User's email address
        :return: PasswordResetToken or None if not found/expired
        """
        token = self._tokens.get(email)
        if token and not token.is_expired():
            return token
        return None

    def validate_token(self, email: str, token: str) -> bool:
        """
        Validate a password reset token.

        :param email: User's email address
        :param token: The token to validate
        :return: True if valid, False otherwise
        """
        stored = self.get_token(email)
        if not stored:
            return False

        # Hash the provided token and compare
        return self._hash_token(token) == stored.token

    def delete_token(self, email: str) -> bool:
        """
        Delete a password reset token.

        :param email: User's email address
        :return: True if deleted, False if not found
        """
        if email in self._tokens:
            del self._tokens[email]
            return True
        return False

    def reset_password(self, email: str, token: str, password: str, password_confirm: str) -> bool:
        """
        Reset the user's password.

        :param email: User's email address
        :param token: Password reset token
        :param password: New password
        :param password_confirm: Password confirmation
        :return: True if reset successful
        """
        # Validate token
        if not self.validate_token(email, token):
            return False

        # Check password confirmation
        if password != password_confirm:
            return False

        # In a real implementation, this would update the user's password in the database
        # For now, we'll just return success
        # The user provider would handle the actual password update

        # Delete the token after successful reset
        self.delete_token(email)

        return True

    def _hash_token(self, token: str) -> str:
        """Hash a token for secure storage."""
        return hashlib.sha256(token.encode()).hexdigest()

    def get_users_with_expired_tokens(self) -> List[str]:
        """Get list of emails with expired tokens."""
        return [
            email for email, token in self._tokens.items()
            if token.is_expired()
        ]

    def cleanup_expired_tokens(self) -> int:
        """Remove all expired tokens and return count."""
        expired = self.get_users_with_expired_tokens()
        for email in expired:
            del self._tokens[email]
        return len(expired)


class PasswordConfirmation:
    """
    LaravelPy Password Confirmation.

    Handles password confirmation checks for sensitive operations.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._password_confirmed_at: Optional[datetime] = None
        self._confirmation_timeout: int = 10800  # 3 hours default (Laravel default)

    def confirm_password(self) -> None:
        """Mark password as confirmed at current time."""
        self._password_confirmed_at = datetime.now()

    def password_confirmed(self) -> bool:
        """Check if password was confirmed recently."""
        if self._password_confirmed_at is None:
            return False

        elapsed = (datetime.now() - self._password_confirmed_at).total_seconds()
        return elapsed < self._confirmation_timeout

    def set_timeout(self, minutes: int) -> None:
        """Set the password confirmation timeout in minutes."""
        self._confirmation_timeout = minutes * 60

    def clear_confirmation(self) -> None:
        """Clear the password confirmation."""
        self._password_confirmed_at = None


# Convenience functions
def password_reset_broker(app: Any = None, user_provider: Any = None) -> PasswordResetBroker:
    """Create a new PasswordResetBroker instance."""
    return PasswordResetBroker(app, user_provider)


def password_confirmation(app: Any = None) -> PasswordConfirmation:
    """Create a new PasswordConfirmation instance."""
    return PasswordConfirmation(app)