"""Email message and attachment classes."""

from dataclasses import dataclass, field
from typing import Any
from email.mime.base import MIMEBase
from email import encoders
import mimetypes


@dataclass
class Attachment:
    """Email attachment with content and metadata."""
    filename: str
    content: bytes
    mimetype: str | None = None
    disposition: str = "attachment"  # "attachment" or "inline"
    content_id: str | None = None  # For inline attachments (CID)

    def __post_init__(self):
        if self.mimetype is None:
            self.mimetype, _ = mimetypes.guess_type(self.filename)
            if self.mimetype is None:
                self.mimetype = "application/octet-stream"


@dataclass
class Message:
    """Email message builder."""

    subject: str = ""
    from_email: str | None = None
    from_name: str | None = None
    to: list[str] = field(default_factory=list)
    cc: list[str] = field(default_factory=list)
    bcc: list[str] = field(default_factory=list)
    text: str | None = None
    html: str | None = None
    attachments: list[Attachment] = field(default_factory=list)
    headers: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    reply_to: list[str] = field(default_factory=list)

    def with_subject(self, subject: str) -> "Message":
        self.subject = subject
        return self

    def with_from(self, email: str, name: str | None = None) -> "Message":
        self.from_email = email
        self.from_name = name
        return self

    def with_to(self, *emails: str) -> "Message":
        self.to.extend(emails)
        return self

    def with_cc(self, *emails: str) -> "Message":
        self.cc.extend(emails)
        return self

    def with_bcc(self, *emails: str) -> "Message":
        self.bcc.extend(emails)
        return self

    def with_reply_to(self, *emails: str) -> "Message":
        self.reply_to.extend(emails)
        return self

    def with_text(self, text: str) -> "Message":
        self.text = text
        return self

    def with_html(self, html: str) -> "Message":
        self.html = html
        return self

    def attach(
        self,
        filename: str,
        content: bytes,
        mimetype: str | None = None,
        disposition: str = "attachment",
        content_id: str | None = None,
    ) -> "Message":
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
    ) -> "Message":
        with open(path, "rb") as f:
            content = f.read()
        fname = filename or path.split("/")[-1]
        return self.attach(fname, content, mimetype, disposition, content_id)

    def with_header(self, key: str, value: str) -> "Message":
        self.headers[key] = value
        return self

    def with_metadata(self, key: str, value: Any) -> "Message":
        self.metadata[key] = value
        return self

    def get_recipients(self) -> list[str]:
        """Get all recipients (to, cc, bcc)."""
        return self.to + self.cc + self.bcc

    def has_attachments(self) -> bool:
        return len(self.attachments) > 0

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "subject": self.subject,
            "from_email": self.from_email,
            "from_name": self.from_name,
            "to": self.to,
            "cc": self.cc,
            "bcc": self.bcc,
            "reply_to": self.reply_to,
            "text": self.text,
            "html": self.html,
            "attachments": [
                {
                    "filename": a.filename,
                    "mimetype": a.mimetype,
                    "disposition": a.disposition,
                    "content_id": a.content_id,
                    "size": len(a.content),
                }
                for a in self.attachments
            ],
            "headers": self.headers,
            "metadata": self.metadata,
        }