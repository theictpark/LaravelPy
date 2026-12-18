"""LaravelPy Email Verification."""

from __future__ import annotations

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, List
from dataclasses import dataclass, field


@dataclass
class EmailVerificationToken:
    """Represents an email verification token."""
    email: str
    token: str
    created_at: datetime
    expires_at: datetime

    def is_expired(self) -> bool:
        """Check if the token has expired."""
        return datetime.now() > self.expires_at


class EmailVerificationBroker:
    """
    LaravelPy Email Verification Broker.

    Handles email verification token creation, validation, and user email updates.
    """

    def __init__(self, app: Any = None, user_provider: Any = None) -> None:
        self.app = app
        self.user_provider = user_provider
        self._tokens: Dict[str, EmailVerificationToken] = {}
        self.expire_minutes: int = 60  # Default 60 minutes

    def create_token(self, email: str) -> str:
        """
        Create an email verification token for the given email.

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

        verification_token = EmailVerificationToken(
            email=email,
            token=token_hash,
            created_at=now,
            expires_at=expires_at
        )

        # Store token (keyed by email for easy lookup)
        self._tokens[email] = verification_token

        return token

    def get_token(self, email: str) -> Optional[EmailVerificationToken]:
        """
        Get the email verification token for the given email.

        :param email: User's email address
        :return: EmailVerificationToken or None if not found/expired
        """
        token = self._tokens.get(email)
        if token and not token.is_expired():
            return token
        return None

    def validate_token(self, email: str, token: str) -> bool:
        """
        Validate an email verification token.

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
        Delete an email verification token.

        :param email: User's email address
        :return: True if deleted, False if not found
        """
        if email in self._tokens:
            del self._tokens[email]
            return True
        return False

    def verify_email(self, email: str, token: str) -> bool:
        """
        Verify the user's email.

        :param email: User's email address
        :param token: Verification token
        :return: True if verification successful
        """
        # Validate token
        if not self.validate_token(email, token):
            return False

        # In a real implementation, this would update the user's email_verified_at in the database
        # For now, we'll just return success

        # Delete the token after successful verification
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


class MustVerifyEmail:
    """
    LaravelPy MustVerifyEmail trait/mixin.

    Provides email verification methods for user models.
    """

    def __init__(self) -> None:
        self._email_verified_at: Optional[datetime] = None

    @property
    def email_verified_at(self) -> Optional[datetime]:
        """Get the email verified timestamp."""
        return self._email_verified_at

    def has_verified_email(self) -> bool:
        """Check if the user's email is verified."""
        return self._email_verified_at is not None

    def mark_email_as_verified(self) -> None:
        """Mark the user's email as verified."""
        self._email_verified_at = datetime.now()

    def send_email_verification_notification(self) -> None:
        """Send email verification notification."""
        # In a real implementation, this would send an email
        pass


# Convenience functions
def email_verification_broker(app: Any = None, user_provider: Any = None) -> EmailVerificationBroker:
    """Create a new EmailVerificationBroker instance."""
    return EmailVerificationBroker(app, user_provider)


def must_verify_email() -> MustVerifyEmail:
    """Create a new MustVerifyEmail instance."""
    return MustVerifyEmail()