"""Mail fake for testing."""

from __future__ import annotations

from typing import Any, Callable
from dataclasses import dataclass, field
from laravelpy_mail.message import Message
from laravelpy_mail.transport import Envelope, ArrayTransport


@dataclass
class SentEmail:
    """Record of a sent email for testing assertions."""
    envelope: Envelope
    mailable_class: str | None = None
    queue: str | None = None
    delay: int = 0


class MailFake:
    """Fake mail transport for testing."""

    def __init__(self):
        self.sent: list[SentEmail] = []
        self.queued: list[SentEmail] = []

    def record_sent(self, envelope: Envelope, mailable_class: str | None = None) -> None:
        """Record a sent email."""
        self.sent.append(SentEmail(envelope=envelope, mailable_class=mailable_class))

    def record_queued(self, envelope: Envelope, mailable_class: str | None = None, queue: str | None = None, delay: int = 0) -> None:
        """Record a queued email."""
        self.queued.append(SentEmail(envelope=envelope, mailable_class=mailable_class, queue=queue, delay=delay))

    def assert_sent(self, count: int | None = None, callback: callable | None = None) -> None:
        """Assert that emails were sent."""
        if count is not None:
            assert len(self.sent) == count, f"Expected {count} sent emails, got {len(self.sent)}"

        if callback:
            matches = [e for e in self.sent if callback(e.envelope)]
            assert len(matches) > 0, "No sent emails matched the callback"

    def assert_not_sent(self, callback: callable | None = None) -> None:
        """Assert that no emails were sent matching callback."""
        if callback:
            matches = [e for e in self.sent if callback(e.envelope)]
            assert len(matches) == 0, f"Expected no matching sent emails, got {len(matches)}"
        else:
            assert len(self.sent) == 0, f"Expected no sent emails, got {len(self.sent)}"

    def assert_queued(self, count: int | None = None, callback: callable | None = None) -> None:
        """Assert that emails were queued."""
        if count is not None:
            assert len(self.queued) == count, f"Expected {count} queued emails, got {len(self.queued)}"

        if callback:
            matches = [e for e in self.queued if callback(e.envelope)]
            assert len(matches) > 0, "No queued emails matched the callback"

    def assert_not_queued(self, callback: callable | None = None) -> None:
        """Assert that no emails were queued matching callback."""
        if callback:
            matches = [e for e in self.queued if callback(e.envelope)]
            assert len(matches) == 0, f"Expected no matching queued emails, got {len(matches)}"
        else:
            assert len(self.queued) == 0, f"Expected no queued emails, got {len(self.queued)}"

    def assert_sent_to(self, email: str) -> None:
        """Assert that an email was sent to a specific address."""
        for sent in self.sent:
            if email in sent.envelope.to or email in sent.envelope.cc or email in sent.envelope.bcc:
                return
        raise AssertionError(f"No email sent to {email}")

    def assert_queued_to(self, email: str) -> None:
        """Assert that an email was queued to a specific address."""
        for queued in self.queued:
            if email in queued.envelope.to or email in queued.envelope.cc or email in queued.envelope.bcc:
                return
        raise AssertionError(f"No email queued to {email}")

    def assert_sent_with_subject(self, subject: str) -> None:
        """Assert that an email was sent with a specific subject."""
        for sent in self.sent:
            if sent.envelope.subject == subject:
                return
        raise AssertionError(f"No email sent with subject: {subject}")

    def assert_queued_with_subject(self, subject: str) -> None:
        """Assert that an email was queued with a specific subject."""
        for queued in self.queued:
            if queued.envelope.subject == subject:
                return
        raise AssertionError(f"No email queued with subject: {subject}")

    def get_sent(self) -> list[SentEmail]:
        """Get all sent emails."""
        return self.sent

    def get_queued(self) -> list[SentEmail]:
        """Get all queued emails."""
        return self.queued

    def reset(self) -> None:
        """Reset the fake."""
        self.sent.clear()
        self.queued.clear()


# Global fake instance
_mail_fake: MailFake | None = None


def get_mail_fake() -> MailFake:
    """Get the global mail fake instance."""
    global _mail_fake
    if _mail_fake is None:
        _mail_fake = MailFake()
    return _mail_fake


def reset_mail_fake() -> None:
    """Reset the global mail fake."""
    global _mail_fake
    if _mail_fake:
        _mail_fake.reset()