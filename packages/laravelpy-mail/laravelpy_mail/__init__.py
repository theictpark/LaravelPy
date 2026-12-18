"""laravelpy-mail: Mail with SMTP transport, templates, attachments, and queued mail."""

from laravelpy_mail.manager import MailManager, MailConfig
from laravelpy_mail.message import Message, Attachment
from laravelpy_mail.transport import TransportInterface, SMTPTransport, MailgunTransport, SESTransport, PostmarkTransport, LogTransport, ArrayTransport, NullTransport, Envelope
from laravelpy_mail.mailable import Mailable
from laravelpy_mail.fake import MailFake, get_mail_fake, reset_mail_fake

__all__ = [
    "MailManager",
    "MailConfig",
    "Message",
    "Attachment",
    "TransportInterface",
    "SMTPTransport",
    "MailgunTransport",
    "SESTransport",
    "PostmarkTransport",
    "LogTransport",
    "ArrayTransport",
    "NullTransport",
    "Envelope",
    "Mailable",
    "MailFake",
    "get_mail_fake",
    "reset_mail_fake",
]

__version__ = "0.1.0"