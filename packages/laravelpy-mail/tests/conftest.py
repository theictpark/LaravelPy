"""Pytest configuration for laravelpy-mail tests."""

import pytest
from laravelpy_core import Container
from laravelpy_mail import MailManager, MailConfig
from laravelpy_mail.transport import ArrayTransport


@pytest.fixture
def container():
    """Create a container for testing."""
    return Container()


@pytest.fixture
def mail_config():
    """Create a test mail configuration."""
    return MailConfig(
        default="array",
        from_email="test@example.com",
        from_name="Test Sender",
        transports={
            "array": {"driver": "array"},
            "smtp": {"driver": "smtp", "host": "localhost", "port": 587},
            "log": {"driver": "log"},
        }
    )


@pytest.fixture
def mail_manager(container, mail_config):
    """Create a mail manager for testing."""
    return MailManager(container, mail_config)


@pytest.fixture
def array_transport(mail_manager):
    """Get the array transport for testing."""
    return mail_manager.transport("array")