"""Mail transport interfaces and implementations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Any
import smtplib
import ssl
import json
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

logger = logging.getLogger(__name__)


@dataclass
class Attachment:
    """Email attachment."""
    filename: str
    content: bytes
    mimetype: str = "application/octet-stream"
    disposition: str = "attachment"
    content_id: str | None = None


@dataclass
class Envelope:
    """Email envelope with all send data."""
    message: "Message"
    from_email: str
    from_name: str | None
    to: list[str]
    cc: list[str]
    bcc: list[str]
    subject: str
    text: str | None
    html: str | None
    attachments: list[Attachment]
    headers: dict[str, str]
    metadata: dict[str, Any]


class TransportInterface(ABC):
    """Base interface for mail transports."""

    @abstractmethod
    def send(self, envelope: Envelope) -> bool:
        """Send an email envelope."""
        pass


class SMTPTransport(TransportInterface):
    """SMTP mail transport."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 587,
        username: str | None = None,
        password: str | None = None,
        encryption: str | None = "tls",  # "tls", "ssl", None
        timeout: int = 30,
        auth_mode: str | None = None,
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.encryption = encryption
        self.timeout = timeout
        self.auth_mode = auth_mode

    def send(self, envelope: Envelope) -> bool:
        try:
            msg = self._build_message(envelope)

            if self.encryption == "ssl":
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.host, self.port, context=context, timeout=self.timeout) as server:
                    self._authenticate(server)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                    if self.encryption == "tls":
                        context = ssl.create_default_context()
                        server.starttls(context=context)
                    self._authenticate(server)
                    server.send_message(msg)

            logger.info(f"Email sent via SMTP to {', '.join(envelope.to)}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email via SMTP: {e}")
            return False

    def _authenticate(self, server: smtplib.SMTP) -> None:
        if self.username and self.password:
            if self.auth_mode == "login":
                server.login(self.username, self.password)
            else:
                server.login(self.username, self.password)

    def _build_message(self, envelope: Envelope) -> MIMEMultipart:
        msg = MIMEMultipart("alternative")

        # Headers
        msg["Subject"] = envelope.subject
        from_addr = envelope.from_email
        if envelope.from_name:
            from_addr = f"{envelope.from_name} <{envelope.from_email}>"
        msg["From"] = from_addr
        msg["To"] = ", ".join(envelope.to)
        if envelope.cc:
            msg["Cc"] = ", ".join(envelope.cc)

        # Custom headers
        for key, value in envelope.headers.items():
            msg[key] = value

        # Body parts
        if envelope.text:
            text_part = MIMEText(envelope.text, "plain", "utf-8")
            msg.attach(text_part)

        if envelope.html:
            html_part = MIMEText(envelope.html, "html", "utf-8")
            msg.attach(html_part)

        # Attachments
        for attachment in envelope.attachments:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.content)
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f'{attachment.disposition}; filename="{attachment.filename}"'
            )
            if attachment.content_id:
                part.add_header("Content-ID", f"<{attachment.content_id}>")
            part.add_header("Content-Type", attachment.mimetype)
            msg.attach(part)

        return msg


class MailgunTransport(TransportInterface):
    """Mailgun HTTP API transport."""

    def __init__(
        self,
        domain: str,
        api_key: str,
        endpoint: str = "https://api.mailgun.net/v3",
        timeout: int = 30,
    ):
        self.domain = domain
        self.api_key = api_key
        self.endpoint = endpoint.rstrip("/")
        self.timeout = timeout

    def send(self, envelope: Envelope) -> bool:
        try:
            import requests

            url = f"{self.endpoint}/{self.domain}/messages"

            data = {
                "from": self._format_address(envelope.from_email, envelope.from_name),
                "to": envelope.to,
                "subject": envelope.subject,
            }

            if envelope.cc:
                data["cc"] = envelope.cc
            if envelope.bcc:
                data["bcc"] = envelope.bcc
            if envelope.text:
                data["text"] = envelope.text
            if envelope.html:
                data["html"] = envelope.html

            # Custom headers
            for key, value in envelope.headers.items():
                data[f"h:{key}"] = value

            files = []
            for attachment in envelope.attachments:
                files.append(("attachment", (attachment.filename, attachment.content, attachment.mimetype)))

            response = requests.post(
                url,
                auth=("api", self.api_key),
                data=data,
                files=files if files else None,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                logger.info(f"Email sent via Mailgun to {', '.join(envelope.to)}")
                return True
            else:
                logger.error(f"Mailgun error: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"Failed to send email via Mailgun: {e}")
            return False

    def _format_address(self, email: str, name: str | None) -> str:
        if name:
            return f"{name} <{email}>"
        return email


class SESTransport(TransportInterface):
    """AWS SES transport."""

    def __init__(
        self,
        region: str = "us-east-1",
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        endpoint: str | None = None,
    ):
        self.region = region
        self.access_key_id = access_key_id
        self.secret_access_key = secret_access_key
        self.endpoint = endpoint

    def send(self, envelope: Envelope) -> bool:
        try:
            import boto3
            from botocore.exceptions import ClientError

            session = boto3.Session(
                aws_access_key_id=self.access_key_id,
                aws_secret_access_key=self.secret_access_key,
                region_name=self.region,
            )

            client = session.client(
                "ses",
                endpoint_url=self.endpoint,
            )

            # Build raw message
            msg = MIMEMultipart("mixed")
            msg["Subject"] = envelope.subject
            from_addr = envelope.from_email
            if envelope.from_name:
                from_addr = f"{envelope.from_name} <{envelope.from_email}>"
            msg["From"] = from_addr
            msg["To"] = ", ".join(envelope.to)
            if envelope.cc:
                msg["Cc"] = ", ".join(envelope.cc)

            for key, value in envelope.headers.items():
                msg[key] = value

            # Create alternative part for text/html
            alternative = MIMEMultipart("alternative")
            if envelope.text:
                alternative.attach(MIMEText(envelope.text, "plain", "utf-8"))
            if envelope.html:
                alternative.attach(MIMEText(envelope.html, "html", "utf-8"))
            msg.attach(alternative)

            # Add attachments
            for attachment in envelope.attachments:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment.content)
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f'{attachment.disposition}; filename="{attachment.filename}"'
                )
                if attachment.content_id:
                    part.add_header("Content-ID", f"<{attachment.content_id}>")
                part.add_header("Content-Type", attachment.mimetype)
                msg.attach(part)

            response = client.send_raw_email(
                Source=envelope.from_email,
                Destinations=envelope.to + envelope.cc + envelope.bcc,
                RawMessage={"Data": msg.as_string()},
            )

            logger.info(f"Email sent via SES: {response['MessageId']}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email via SES: {e}")
            return False


class PostmarkTransport(TransportInterface):
    """Postmark HTTP API transport."""

    def __init__(
        self,
        server_token: str,
        endpoint: str = "https://api.postmarkapp.com",
        timeout: int = 30,
    ):
        self.server_token = server_token
        self.endpoint = endpoint.rstrip("/")
        self.timeout = timeout

    def send(self, envelope: Envelope) -> bool:
        try:
            import requests

            url = f"{self.endpoint}/email"

            data = {
                "From": self._format_address(envelope.from_email, envelope.from_name),
                "To": ", ".join(envelope.to),
                "Subject": envelope.subject,
            }

            if envelope.cc:
                data["Cc"] = ", ".join(envelope.cc)
            if envelope.bcc:
                data["Bcc"] = ", ".join(envelope.bcc)
            if envelope.text:
                data["TextBody"] = envelope.text
            if envelope.html:
                data["HtmlBody"] = envelope.html

            # Custom headers
            headers = []
            for key, value in envelope.headers.items():
                headers.append({"Name": key, "Value": value})
            if headers:
                data["Headers"] = headers

            # Attachments
            if envelope.attachments:
                data["Attachments"] = [
                    {
                        "Name": a.filename,
                        "Content": a.content.decode("latin-1") if isinstance(a.content, bytes) else a.content,
                        "ContentType": a.mimetype,
                        "ContentID": a.content_id,
                    }
                    for a in envelope.attachments
                ]

            response = requests.post(
                url,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "X-Postmark-Server-Token": self.server_token,
                },
                json=data,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                logger.info(f"Email sent via Postmark to {', '.join(envelope.to)}")
                return True
            else:
                logger.error(f"Postmark error: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"Failed to send email via Postmark: {e}")
            return False

    def _format_address(self, email: str, name: str | None) -> str:
        if name:
            return f"{name} <{email}>"
        return email


class LogTransport(TransportInterface):
    """Log transport for development - logs emails instead of sending."""

    def __init__(self, logger_name: str = "laravelpy.mail"):
        self.logger = logging.getLogger(logger_name)

    def send(self, envelope: Envelope) -> bool:
        self.logger.info(
            f"[MAIL] To: {', '.join(envelope.to)} "
            f"Subject: {envelope.subject} "
            f"From: {envelope.from_email} "
            f"Text: {envelope.text[:100] if envelope.text else 'N/A'}..."
        )
        return True


class ArrayTransport(TransportInterface):
    """Array transport for testing - stores sent emails in memory."""

    def __init__(self):
        self.sent: list[Envelope] = []

    def send(self, envelope: Envelope) -> bool:
        self.sent.append(envelope)
        return True

    def clear(self) -> None:
        self.sent.clear()


class NullTransport(TransportInterface):
    """Null transport - discards all emails (for testing)."""

    def send(self, envelope: Envelope) -> bool:
        return True