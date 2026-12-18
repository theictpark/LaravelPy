"""Mailable base class for Laravel-style email classes."""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass, field
from typing import Any
from laravelpy_core import Container
from laravelpy_mail.message import Message, Attachment
from laravelpy_mail.manager import MailManager


@dataclass
class Mailable:
    """Base class for mailable email classes (Laravel-style)."""

    subject: str = ""
    from_email: str | None = None
    from_name: str | None = None
    to: list[str] = field(default_factory=list)
    cc: list[str] = field(default_factory=list)
    bcc: list[str] = field(default_factory=list)
    reply_to: list[str] = field(default_factory=list)
    text: str | None = None
    html: str | None = None
    attachments: list[Attachment] = field(default_factory=list)
    headers: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    # Template support
    view: str | None = None
    view_data: dict[str, Any] = field(default_factory=dict)
    text_view: str | None = None
    text_view_data: dict[str, Any] = field(default_factory=dict)

    # Queue support
    queue: str | None = None
    connection: str | None = None
    delay: int = 0
    tries: int = 1
    backoff: int | list[int] | None = None
    timeout: int | None = None

    # Container for dependency injection
    _container: Container | None = field(default=None, repr=False)

    def __post_init__(self):
        self.build()

    def build(self) -> None:
        """Build the message. Override in subclasses."""
        pass

    @abstractmethod
    def build_message(self, message: Message) -> None:
        """Build the message content. Override in subclasses."""
        pass

    def with_container(self, container: Container) -> "Mailable":
        """Set the container for dependency injection."""
        self._container = container
        return self

    def send(self, transport: str | None = None) -> bool:
        """Send the email synchronously."""
        if not self._container:
            raise RuntimeError("Container not set. Use with_container() or bind in service provider.")

        manager = self._container.make(MailManager)
        message = self._to_message()
        return manager.send(message, transport)

    def queue(self, queue: str | None = None, transport: str | None = None) -> bool:
        """Queue the email for later sending."""
        if not self._container:
            raise RuntimeError("Container not set. Use with_container() or bind in service provider.")

        manager = self._container.make(MailManager)
        message = self._to_message()
        return manager.queue(message, queue or self.queue, transport)

    def later(self, delay: int, queue: str | None = None, transport: str | None = None) -> bool:
        """Queue the email to be sent after a delay (seconds)."""
        if not self._container:
            raise RuntimeError("Container not set. Use with_container() or bind in service provider.")

        manager = self._container.make(MailManager)
        message = self._to_message()
        return manager.later(delay, message, queue or self.queue, transport)

    def _to_message(self) -> Message:
        """Convert to a Message object."""
        message = Message(
            subject=self.subject,
            from_email=self.from_email,
            from_name=self.from_name,
            to=self.to,
            cc=self.cc,
            bcc=self.bcc,
            reply_to=self.reply_to,
            text=self.text,
            html=self.html,
            attachments=self.attachments,
            headers=self.headers,
            metadata=self.metadata,
        )

        # Allow subclasses to modify the message
        self.build_message(message)

        return message

    # Fluent setters (prefixed with with_ to avoid attribute conflicts)
    def with_subject(self, subject: str) -> "Mailable":
        self.subject = subject
        return self

    def with_from(self, email: str, name: str | None = None) -> "Mailable":
        self.from_email = email
        self.from_name = name
        return self

    def with_to(self, *emails: str) -> "Mailable":
        self.to.extend(emails)
        return self

    def with_cc(self, *emails: str) -> "Mailable":
        self.cc.extend(emails)
        return self

    def with_bcc(self, *emails: str) -> "Mailable":
        self.bcc.extend(emails)
        return self

    def with_reply_to(self, *emails: str) -> "Mailable":
        self.reply_to.extend(emails)
        return self

    def attach(
        self,
        filename: str,
        content: bytes,
        mimetype: str | None = None,
        disposition: str = "attachment",
        content_id: str | None = None,
    ) -> "Mailable":
        self.attachments.append(Attachment(
            filename=filename,
            content=content,
            mimetype=mimetype,
            disposition=disposition,
            content_id=content_id,
        ))
        return self

    def attach_from_path(
        self,
        path: str,
        filename: str | None = None,
        mimetype: str | None = None,
        disposition: str = "attachment",
        content_id: str | None = None,
    ) -> "Mailable":
        with open(path, "rb") as f:
            content = f.read()
        fname = filename or path.split("/")[-1]
        return self.attach(fname, content, mimetype, disposition, content_id)

    def with_header(self, key: str, value: str) -> "Mailable":
        self.headers[key] = value
        return self

    def with_metadata(self, key: str, value: Any) -> "Mailable":
        self.metadata[key] = value
        return self

    def with_view(self, view: str, data: dict[str, Any] | None = None) -> "Mailable":
        self.view = view
        if data:
            self.view_data.update(data)
        return self

    def with_text_view(self, view: str, data: dict[str, Any] | None = None) -> "Mailable":
        self.text_view = view
        if data:
            self.text_view_data.update(data)
        return self

    def on_queue(self, queue: str) -> "Mailable":
        self.queue = queue
        return self

    def on_connection(self, connection: str) -> "Mailable":
        self.connection = connection
        return self

    def with_delay(self, seconds: int) -> "Mailable":
        self.delay = seconds
        return self

    def with_tries(self, count: int) -> "Mailable":
        self.tries = count
        return self

    def with_backoff(self, seconds: int | list[int]) -> "Mailable":
        self.backoff = seconds
        return self

    def with_text(self, text: str) -> "Mailable":
        self.text = text
        return self

    def with_timeout(self, seconds: int) -> "Mailable":
        self.timeout = seconds
        return self