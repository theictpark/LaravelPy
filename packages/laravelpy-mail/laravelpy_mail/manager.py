"""Mail manager for handling multiple transports and sending emails."""

from __future__ import annotations

from typing import Any, Callable
from dataclasses import dataclass
import logging

from laravelpy_core import Container
from laravelpy_mail.transport import (
    TransportInterface,
    SMTPTransport,
    MailgunTransport,
    SESTransport,
    PostmarkTransport,
    LogTransport,
    ArrayTransport,
    NullTransport,
    Envelope,
)
from laravelpy_mail.message import Message, Attachment

logger = logging.getLogger(__name__)


@dataclass
class MailConfig:
    """Mail configuration."""
    default: str = "smtp"
    from_email: str | None = None
    from_name: str | None = None
    transports: dict[str, dict] = None

    def __post_init__(self):
        if self.transports is None:
            self.transports = {}


class MailManager:
    """Manages mail transports and sending emails."""

    def __init__(self, container: Container | None = None, config: MailConfig | None = None):
        self.container = container
        self.config = config or MailConfig()
        self._transports: dict[str, TransportInterface] = {}
        self._resolved: dict[str, TransportInterface] = {}
        self._fake_transport: ArrayTransport | None = None

    def transport(self, name: str | None = None) -> TransportInterface:
        """Get a transport by name."""
        if self._fake_transport is not None and (name is None or name == "fake"):
            return self._fake_transport
        name = name or self.config.default
        if name not in self._resolved:
            self._resolved[name] = self._create_transport(name)
        return self._resolved[name]

    def _create_transport(self, name: str) -> TransportInterface:
        """Create a transport instance from configuration."""
        config = self.config.transports.get(name, {})

        driver = config.get("driver", "smtp")

        if driver == "smtp":
            return SMTPTransport(
                host=config.get("host", "localhost"),
                port=config.get("port", 587),
                username=config.get("username"),
                password=config.get("password"),
                encryption=config.get("encryption", "tls"),
                timeout=config.get("timeout", 30),
                auth_mode=config.get("auth_mode"),
            )
        elif driver == "mailgun":
            return MailgunTransport(
                domain=config.get("domain", ""),
                api_key=config.get("api_key", ""),
                endpoint=config.get("endpoint", "https://api.mailgun.net/v3"),
                timeout=config.get("timeout", 30),
            )
        elif driver == "ses":
            return SESTransport(
                region=config.get("region", "us-east-1"),
                access_key_id=config.get("access_key_id"),
                secret_access_key=config.get("secret_access_key"),
                endpoint=config.get("endpoint"),
            )
        elif driver == "postmark":
            return PostmarkTransport(
                server_token=config.get("server_token", ""),
                endpoint=config.get("endpoint", "https://api.postmarkapp.com"),
                timeout=config.get("timeout", 30),
            )
        elif driver == "log":
            return LogTransport()
        elif driver == "array":
            return ArrayTransport()
        elif driver == "null":
            return NullTransport()
        else:
            raise ValueError(f"Unknown mail driver: {driver}")

    def send(self, message: Message, transport: str | None = None) -> bool:
        """Send a message."""
        envelope = self._build_envelope(message)
        transport_name = transport or self.config.default

        # If using fake or array transport, use the fake transport
        if transport_name in ("fake", "array") and self._fake_transport is not None:
            return self._fake_transport.send(envelope)

        return self.transport(transport_name).send(envelope)

    def send_sync(self, message: Message, transport: str | None = None) -> bool:
        """Alias for send()."""
        return self.send(message, transport)

    def queue(self, message: Message, queue: str | None = None, transport: str | None = None) -> bool:
        """Queue a message for later sending."""
        if not self.container:
            raise RuntimeError("Container required for queued mail")

        from laravelpy_queue import QueueManager, Job

        queue_manager = self.container.make(QueueManager)
        if not queue_manager:
            raise RuntimeError("QueueManager not bound in container")

        # Create a job that sends the email
        class SendMailJob(Job):
            def __init__(self, message: Message, transport: str | None = None):
                self.message = message
                self.transport = transport

            def handle(self) -> None:
                manager = self.container.make(MailManager)
                manager.send(self.message, self.transport)

        job = SendMailJob(message, transport)
        queue_manager.connection(queue).push(job)
        return True

    def later(self, delay: int, message: Message, queue: str | None = None, transport: str | None = None) -> bool:
        """Queue a message to be sent after a delay (seconds)."""
        if not self.container:
            raise RuntimeError("Container required for queued mail")

        from laravelpy_queue import QueueManager, Job

        queue_manager = self.container.make(QueueManager)
        if not queue_manager:
            raise RuntimeError("QueueManager not bound in container")

        class SendMailJob(Job):
            def __init__(self, message: Message, transport: str | None = None):
                self.message = message
                self.transport = transport

            def handle(self) -> None:
                manager = self.container.make(MailManager)
                manager.send(self.message, self.transport)

        job = SendMailJob(message, transport)
        job.with_delay(delay)
        queue_manager.connection(queue).push(job)
        return True

    def _build_envelope(self, message: Message) -> Envelope:
        """Build an envelope from a message."""
        return Envelope(
            message=message,
            from_email=message.from_email or self.config.from_email or "noreply@example.com",
            from_name=message.from_name or self.config.from_name,
            to=message.to,
            cc=message.cc,
            bcc=message.bcc,
            subject=message.subject,
            text=message.text,
            html=message.html,
            attachments=message.attachments,
            headers=message.headers,
            metadata=message.metadata,
        )

    def raw(self, text: str, callback: Callable, transport: str | None = None) -> bool:
        """Send a raw text email."""
        message = Message(text=text)
        callback(message)
        return self.send(message, transport)

    def html(self, html: str, callback: Callable, transport: str | None = None) -> bool:
        """Send an HTML email."""
        message = Message(html=html)
        callback(message)
        return self.send(message, transport)

    def fake(self) -> ArrayTransport:
        """Get a fake transport for testing."""
        self._fake_transport = ArrayTransport()
        self._resolved["fake"] = self._fake_transport
        return self._fake_transport

    def assert_sent(self, count: int | None = None, callback: Callable | None = None) -> None:
        """Assert that emails were sent (for testing with fake transport)."""
        fake = self._fake_transport
        if not fake:
            raise AssertionError("Mail fake not enabled. Call MailManager.fake() first.")

        sent = fake.sent
        if count is not None:
            assert len(sent) == count, f"Expected {count} emails, got {len(sent)}"

        if callback:
            matches = [e for e in sent if callback(e)]
            assert len(matches) > 0, "No emails matched the callback"

    def assert_not_sent(self, callback: Callable | None = None) -> None:
        """Assert that no emails were sent matching callback."""
        fake = self._fake_transport
        if not fake:
            raise AssertionError("Mail fake not enabled. Call MailManager.fake() first.")

        sent = fake.sent
        if callback:
            matches = [e for e in sent if callback(e)]
            assert len(matches) == 0, f"Expected no matching emails, got {len(matches)}"
        else:
            assert len(sent) == 0, f"Expected no emails, got {len(sent)}"

    def reset(self) -> None:
        """Reset the fake transport."""
        if self._fake_transport:
            self._fake_transport.clear()


def create_mail_manager(
    container: Container | None = None,
    config: MailConfig | None = None,
) -> MailManager:
    """Factory function to create a MailManager."""
    return MailManager(container, config)