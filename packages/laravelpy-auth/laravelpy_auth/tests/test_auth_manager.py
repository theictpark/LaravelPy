"""Tests for Auth Manager."""

import pytest
from unittest.mock import MagicMock

from laravelpy_auth.auth_manager import AuthManager
from laravelpy_auth.user_provider import UserProvider
from laravelpy_auth.password_reset import PasswordResetBroker, PasswordConfirmation
from laravelpy_auth.email_verification import EmailVerificationBroker, MustVerifyEmail


def create_mock_app():
    """Create a mock app with config_get configured."""
    app = MagicMock()
    # Configure config_get to return proper values
    def config_get(key, default=None):
        config = {
            "session.driver": "file",
            "session.lifetime": 120,
            "session.path": "/",
            "session.domain": None,
            "auth.user.provider": "users",
        }
        return config.get(key, default)
    app.config_get.side_effect = config_get
    return app


class TestUserProvider:
    """Test UserProvider class."""

    def test_retrieve_by_id(self):
        provider = UserProvider()
        user = provider.retrieve_by_id(1)
        assert user is not None
        assert user["id"] == 1
        assert user["email"] == "user-1@example.com"

    def test_retrieve_by_credentials(self):
        provider = UserProvider()
        user = provider.retrieve_by_credentials({"email": "test@example.com"})
        assert user is not None
        assert user["email"] == "test@example.com"

    def test_retrieve_by_credentials_invalid(self):
        provider = UserProvider()
        user = provider.retrieve_by_credentials({"email": "invalid"})
        assert user is None


class TestAuthManager:
    """Test AuthManager class."""

    def test_auth_manager_creation(self):
        """Test AuthManager can be created."""
        manager = AuthManager()
        assert manager is not None

    def test_auth_manager_with_app(self):
        """Test AuthManager with app instance."""
        app = MagicMock()
        manager = AuthManager(app)
        assert manager.app == app

    def test_set_user_provider(self):
        """Test setting a user provider."""
        manager = AuthManager()
        provider = UserProvider()
        manager.set_user_provider(provider)
        retrieved = manager.user_provider()
        assert retrieved == provider

    def test_user_provider_default(self):
        """Test default user provider creation."""
        manager = AuthManager()
        provider = manager.user_provider()
        assert provider is not None
        assert isinstance(provider, UserProvider)

    def test_guard_session_type(self):
        """Test session guard creation."""
        app = create_mock_app()
        manager = AuthManager(app)
        guard = manager.guard("web")
        assert guard is not None

    def test_multi_guard_support(self):
        """Test multiple guards can be created."""
        app = create_mock_app()
        manager = AuthManager(app)

        web_guard = manager.guard("web")
        api_guard = manager.guard("api")

        assert web_guard is not None
        assert api_guard is not None
        # Different guards should be different instances
        assert web_guard is not api_guard


class TestAuthFlow:
    """Test authentication flow."""

    def test_login_logout_flow(self):
        """Test login and logout flow."""
        app = create_mock_app()
        manager = AuthManager(app)

        # Login
        result = manager.login("web", id=1, name="Test User")
        assert result is True

        # Check authentication
        assert manager.check("web") is True
        assert manager.user("web") is not None

        # Logout
        result = manager.logout("web")
        assert result is True

        # Check authentication after logout
        assert manager.check("web") is False

    def test_authenticate_with_credentials(self):
        """Test authentication with credentials."""
        app = create_mock_app()
        manager = AuthManager(app)

        # Set up user provider
        from laravelpy_auth.user_provider import UserProvider
        provider = UserProvider()
        manager.set_user_provider(provider)

        # Authenticate
        user = manager.authenticate("web", {"email": "test@example.com"})
        assert user is not None
        assert user["email"] == "test@example.com"

    def test_authenticate_invalid_credentials(self):
        """Test authentication with invalid credentials."""
        app = create_mock_app()
        manager = AuthManager(app)

        # Authenticate with bad credentials
        user = manager.authenticate("web", {"email": "invalid-email"})
        assert user is None


class TestPasswordReset:
    """Test password reset functionality."""

    def test_password_reset_broker_creation(self):
        """Test password reset broker can be created."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.password_reset_broker()
        assert broker is not None
        assert isinstance(broker, PasswordResetBroker)

    def test_create_reset_token(self):
        """Test creating a password reset token."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.password_reset_broker()

        token = broker.create_token("test@example.com")
        assert token is not None
        assert len(token) > 0

    def test_validate_reset_token(self):
        """Test validating a password reset token."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.password_reset_broker()

        email = "test@example.com"
        token = broker.create_token(email)

        # Validate with correct token
        assert broker.validate_token(email, token) is True

        # Validate with incorrect token
        assert broker.validate_token(email, "wrong-token") is False

    def test_reset_token_expiry(self):
        """Test that reset tokens expire."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.password_reset_broker()

        email = "test@example.com"
        token = broker.create_token(email)

        # Manually expire the token
        import datetime
        for t in broker._tokens.values():
            t.expires_at = datetime.datetime.now() - datetime.timedelta(minutes=1)

        # Token should now be invalid
        assert broker.validate_token(email, token) is False

    def test_delete_reset_token(self):
        """Test deleting a password reset token."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.password_reset_broker()

        email = "test@example.com"
        token = broker.create_token(email)
        assert broker.validate_token(email, token) is True

        # Delete token
        assert broker.delete_token(email) is True
        assert broker.validate_token(email, token) is False

    def test_reset_password(self):
        """Test resetting password."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.password_reset_broker()

        email = "test@example.com"
        token = broker.create_token(email)

        # Reset password with matching confirmation
        assert broker.reset_password(email, token, "newpassword123", "newpassword123") is True

        # Token should be deleted after reset
        assert broker.validate_token(email, token) is False

    def test_reset_password_mismatch(self):
        """Test resetting password with mismatched confirmation."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.password_reset_broker()

        email = "test@example.com"
        token = broker.create_token(email)

        # Reset password with mismatched confirmation
        assert broker.reset_password(email, token, "newpassword123", "differentpassword") is False


class TestPasswordConfirmation:
    """Test password confirmation functionality."""

    def test_password_confirmation_creation(self):
        """Test password confirmation can be created."""
        app = create_mock_app()
        manager = AuthManager(app)
        confirmation = manager.password_confirmation()
        assert confirmation is not None
        assert isinstance(confirmation, PasswordConfirmation)

    def test_confirm_password(self):
        """Test confirming password."""
        app = create_mock_app()
        manager = AuthManager(app)
        confirmation = manager.password_confirmation()

        # Initially not confirmed
        assert confirmation.password_confirmed() is False

        # Confirm password
        confirmation.confirm_password()
        assert confirmation.password_confirmed() is True

    def test_clear_confirmation(self):
        """Test clearing password confirmation."""
        app = create_mock_app()
        manager = AuthManager(app)
        confirmation = manager.password_confirmation()

        confirmation.confirm_password()
        assert confirmation.password_confirmed() is True

        confirmation.clear_confirmation()
        assert confirmation.password_confirmed() is False

    def test_confirmation_timeout(self):
        """Test password confirmation timeout."""
        app = create_mock_app()
        manager = AuthManager(app)
        confirmation = manager.password_confirmation()

        # Set very short timeout
        confirmation.set_timeout(0)  # 0 minutes = expired immediately
        confirmation.confirm_password()

        # Should be expired
        assert confirmation.password_confirmed() is False


class TestEmailVerification:
    """Test email verification functionality."""

    def test_email_verification_broker_creation(self):
        """Test email verification broker can be created."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.email_verification_broker()
        assert broker is not None
        assert isinstance(broker, EmailVerificationBroker)

    def test_create_verification_token(self):
        """Test creating an email verification token."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.email_verification_broker()

        token = broker.create_token("test@example.com")
        assert token is not None
        assert len(token) > 0

    def test_validate_verification_token(self):
        """Test validating an email verification token."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.email_verification_broker()

        email = "test@example.com"
        token = broker.create_token(email)

        # Validate with correct token
        assert broker.validate_token(email, token) is True

        # Validate with incorrect token
        assert broker.validate_token(email, "wrong-token") is False

    def test_verify_email(self):
        """Test verifying email."""
        app = create_mock_app()
        manager = AuthManager(app)
        broker = manager.email_verification_broker()

        email = "test@example.com"
        token = broker.create_token(email)

        # Verify email
        assert broker.verify_email(email, token) is True

        # Token should be deleted after verification
        assert broker.validate_token(email, token) is False

    def test_must_verify_email(self):
        """Test MustVerifyEmail trait."""
        app = create_mock_app()
        manager = AuthManager(app)
        verify_email = manager.must_verify_email()

        assert verify_email is not None
        assert isinstance(verify_email, MustVerifyEmail)
        assert verify_email.has_verified_email() is False

        verify_email.mark_email_as_verified()
        assert verify_email.has_verified_email() is True
        assert verify_email.email_verified_at is not None