"""Tests for laravelpy-mail package."""

import pytest
from laravelpy_mail import (
    MailManager,
    MailConfig,
    Message,
    Attachment,
    Mailable,
    MailFake,
    get_mail_fake,
    reset_mail_fake,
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
from laravelpy_core import Container


class TestMailConfig:
    """Tests for MailConfig."""

    def test_default_config(self):
        config = MailConfig()
        assert config.default == "smtp"
        assert config.from_email is None
        assert config.from_name is None
        assert config.transports == {}

    def test_custom_config(self):
        config = MailConfig(
            default="mailgun",
            from_email="test@example.com",
            from_name="Test",
            transports={"mailgun": {"driver": "mailgun", "domain": "test.com", "api_key": "key"}}
        )
        assert config.default == "mailgun"
        assert config.from_email == "test@example.com"
        assert config.from_name == "Test"
        assert "mailgun" in config.transports


class TestMessage:
    """Tests for Message class."""

    def test_basic_message(self):
        message = Message(
            subject="Test Subject",
            from_email="sender@example.com",
            to=["recipient@example.com"],
            text="Hello World",
        )
        assert message.subject == "Test Subject"
        assert message.from_email == "sender@example.com"
        assert message.to == ["recipient@example.com"]
        assert message.text == "Hello World"

    def test_fluent_interface(self):
        message = (Message()
            .with_subject("Test")
            .with_from("sender@example.com", "Sender Name")
            .with_to("recipient@example.com")
            .with_cc("cc@example.com")
            .with_bcc("bcc@example.com")
            .with_reply_to("reply@example.com")
            .with_text("Text body")
            .with_html("<p>HTML body</p>")
            .with_header("X-Custom", "value")
            .with_metadata("key", "value")
        )
        assert message.subject == "Test"
        assert message.from_email == "sender@example.com"
        assert message.from_name == "Sender Name"
        assert message.to == ["recipient@example.com"]
        assert message.cc == ["cc@example.com"]
        assert message.bcc == ["bcc@example.com"]
        assert message.reply_to == ["reply@example.com"]
        assert message.text == "Text body"
        assert message.html == "<p>HTML body</p>"
        assert message.headers["X-Custom"] == "value"
        assert message.metadata["key"] == "value"

    def test_attachments(self):
        message = Message()
        message.attach("test.txt", b"content", "text/plain")
        message.attach_from_path(__file__, "test.py", "text/x-python")

        assert len(message.attachments) == 2
        assert message.attachments[0].filename == "test.txt"
        assert message.attachments[0].content == b"content"
        assert message.attachments[0].mimetype == "text/plain"
        assert message.attachments[1].filename == "test.py"

    def test_get_recipients(self):
        message = Message(to=["a@example.com"], cc=["b@example.com"], bcc=["c@example.com"])
        recipients = message.get_recipients()
        assert recipients == ["a@example.com", "b@example.com", "c@example.com"]

    def test_has_attachments(self):
        message = Message()
        assert not message.has_attachments()
        message.attach("test.txt", b"content")
        assert message.has_attachments()

    def test_to_dict(self):
        message = Message(
            subject="Test",
            from_email="sender@example.com",
            to=["recipient@example.com"],
            text="Hello",
        )
        message.attach("test.txt", b"content")
        data = message.to_dict()
        assert data["subject"] == "Test"
        assert data["from_email"] == "sender@example.com"
        assert data["to"] == ["recipient@example.com"]
        assert len(data["attachments"]) == 1
        assert data["attachments"][0]["size"] == len(b"content")


class TestAttachment:
    """Tests for Attachment class."""

    def test_auto_mimetype(self):
        attachment = Attachment(filename="test.txt", content=b"content")
        assert attachment.mimetype == "text/plain"

    def test_custom_mimetype(self):
        attachment = Attachment(filename="test.bin", content=b"content", mimetype="application/octet-stream")
        assert attachment.mimetype == "application/octet-stream"

    def test_inline_attachment(self):
        attachment = Attachment(
            filename="image.png",
            content=b"content",
            disposition="inline",
            content_id="image1"
        )
        assert attachment.disposition == "inline"
        assert attachment.content_id == "image1"


class TestTransportInterface:
    """Tests for transport implementations."""

    def test_smtp_transport_creation(self):
        transport = SMTPTransport(host="smtp.example.com", port=587)
        assert transport.host == "smtp.example.com"
        assert transport.port == 587

    def test_mailgun_transport_creation(self):
        transport = MailgunTransport(domain="test.com", api_key="key")
        assert transport.domain == "test.com"
        assert transport.api_key == "key"

    def test_ses_transport_creation(self):
        transport = SESTransport(region="us-west-2")
        assert transport.region == "us-west-2"

    def test_postmark_transport_creation(self):
        transport = PostmarkTransport(server_token="token")
        assert transport.server_token == "token"

    def test_log_transport_creation(self):
        transport = LogTransport()
        assert isinstance(transport, TransportInterface)

    def test_array_transport_creation(self):
        transport = ArrayTransport()
        assert isinstance(transport, TransportInterface)
        assert transport.sent == []

    def test_null_transport_creation(self):
        transport = NullTransport()
        assert isinstance(transport, TransportInterface)


class TestArrayTransport:
    """Tests for ArrayTransport."""

    def test_send_stores_envelope(self):
        transport = ArrayTransport()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        result = transport.send(envelope)
        assert result is True
        assert len(transport.sent) == 1
        assert transport.sent[0] == envelope

    def test_clear(self):
        transport = ArrayTransport()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        transport.send(envelope)
        transport.clear()
        assert transport.sent == []


class TestNullTransport:
    """Tests for NullTransport."""

    def test_send_always_returns_true(self):
        transport = NullTransport()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        result = transport.send(envelope)
        assert result is True


class TestMailManager:
    """Tests for MailManager."""

    @pytest.fixture(autouse=True)
    def reset_fake(self, request):
        """Ensure fake is reset after each test."""
        reset_mail_fake()
        yield
        reset_mail_fake()

    def test_create_manager(self, container):
        config = MailConfig(default="array", from_email="test@example.com")
        manager = MailManager(container, config)
        assert manager.container == container
        assert manager.config == config

    def test_get_transport_caches(self):
        config = MailConfig(default="array", from_email="test@example.com")
        manager = MailManager(config=config)
        transport1 = manager.transport("array")
        transport2 = manager.transport("array")
        assert transport1 is transport2

    def test_send_message_with_fake(self):
        """Test sending message with explicit fake transport."""
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(
            subject="Test",
            from_email="sender@example.com",
            to=["recipient@example.com"],
            text="Hello World",
        )
        result = manager.send(message, transport="array")
        assert result is True
        sent = fake.sent
        assert len(sent) == 1
        sent_msg = sent[0]
        assert sent_msg.subject == "Test"
        assert sent_msg.to == ["recipient@example.com"]
        assert sent_msg.text == "Hello World"

    def test_send_with_html_using_fake(self):
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(
            subject="Test",
            from_email="sender@example.com",
            to=["recipient@example.com"],
            text="Text version",
            html="<p>HTML version</p>",
        )
        manager.send(message, transport="array")
        sent = fake.sent[0]
        assert sent.text == "Text version"
        assert sent.html == "<p>HTML version</p>"

    def test_send_with_attachments_using_fake(self):
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(
            subject="Test",
            from_email="sender@example.com",
            to=["recipient@example.com"],
            text="Hello",
        )
        message.attach("test.txt", b"content", "text/plain")
        manager.send(message, transport="array")
        sent = fake.sent[0]
        assert len(sent.attachments) == 1
        assert sent.attachments[0].filename == "test.txt"
        assert sent.attachments[0].content == b"content"

    def test_send_uses_default_from(self):
        config = MailConfig(default="array", from_email="test@example.com", from_name="Test Sender")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(
            subject="Test",
            to=["recipient@example.com"],
            text="Hello",
        )
        manager.send(message, transport="array")
        sent = fake.sent[0]
        assert sent.from_email == "test@example.com"
        assert sent.from_name == "Test Sender"

    def test_send_with_custom_transport(self):
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["second_array"] = {"driver": "array"}
        manager = MailManager(config=config)
        transport2 = manager.transport("second_array")
        message = Message(
            subject="Test",
            from_email="sender@example.com",
            to=["recipient@example.com"],
            text="Hello",
        )
        manager.send(message, transport="second_array")
        assert len(transport2.sent) == 1

    def test_raw_email_using_fake(self):
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()

        def callback(msg):
            msg.with_to("recipient@example.com")
            msg.with_subject("Raw Test")

        manager.raw("Raw content", callback)
        sent = fake.sent[0]
        assert sent.text == "Raw content"
        assert sent.subject == "Raw Test"
        assert sent.to == ["recipient@example.com"]

    def test_html_email_using_fake(self):
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()

        def callback(msg):
            msg.with_to("recipient@example.com")
            msg.with_subject("HTML Test")

        manager.html("<p>HTML</p>", callback)
        sent = fake.sent[0]
        assert sent.html == "<p>HTML</p>"
        assert sent.subject == "HTML Test"
        assert sent.to == ["recipient@example.com"]

    def test_send_with_cc_and_bcc_using_fake(self):
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(
            subject="Test",
            from_email="sender@example.com",
            to=["primary@example.com"],
            cc=["cc@example.com"],
            bcc=["bcc@example.com"],
            text="Hello",
        )
        manager.send(message, transport="array")
        sent = fake.sent[0]
        assert sent.to == ["primary@example.com"]
        assert sent.cc == ["cc@example.com"]
        assert sent.bcc == ["bcc@example.com"]

    def test_send_with_multiple_attachments_using_fake(self):
        config = MailConfig(default="array", from_email="sender@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(
            subject="Test",
            from_email="sender@example.com",
            to=["recipient@example.com"],
            text="Hello",
        )
        message.attach("test1.txt", b"content1", "text/plain")
        message.attach("test2.txt", b"content2", "text/plain")
        manager.send(message, transport="array")
        sent = fake.sent[0]
        assert len(sent.attachments) == 2


class TestMailable:
    """Tests for Mailable base class."""

    def test_fluent_interface_with_with_prefix(self):
        class TestMailable(Mailable):
            def build_message(self, message: Message) -> None:
                pass

        mailable = (TestMailable()
            .with_subject("Test")
            .with_from("sender@example.com", "Sender")
            .with_to("recipient@example.com")
            .with_cc("cc@example.com")
            .with_bcc("bcc@example.com")
            .with_reply_to("reply@example.com")
            .with_metadata("key", "value")
            .on_queue("emails")
            .on_connection("redis")
            .with_delay(60)
            .with_tries(3)
            .with_backoff([10, 30, 60])
            .with_timeout(120)
        )
        assert mailable.subject == "Test"
        assert mailable.from_email == "sender@example.com"
        assert mailable.from_name == "Sender"
        assert mailable.to == ["recipient@example.com"]
        assert mailable.cc == ["cc@example.com"]
        assert mailable.bcc == ["bcc@example.com"]
        assert mailable.reply_to == ["reply@example.com"]
        assert mailable.headers.get("X-Custom") is None  # Check metadata was set
        assert mailable.metadata["key"] == "value"
        assert mailable.queue == "emails"
        assert mailable.connection == "redis"
        assert mailable.delay == 60
        assert mailable.tries == 3
        assert mailable.backoff == [10, 30, 60]
        assert mailable.timeout == 120

    def test_mailable_attachments(self):
        class TestMailable(Mailable):
            def build_message(self, message: Message) -> None:
                pass

        mailable = TestMailable()
        mailable.attach("test.txt", b"content", "text/plain")
        mailable.attach_from_path(__file__, "test.py")

        assert len(mailable.attachments) == 2
        assert mailable.attachments[0].filename == "test.txt"
        assert mailable.attachments[1].filename == "test.py"

    def test_mailable_view(self):
        class TestMailable(Mailable):
            def build_message(self, message: Message) -> None:
                pass

        mailable = TestMailable()
        mailable.with_view("emails.welcome", {"name": "John"})
        mailable.with_text_view("emails.welcome_text", {"name": "John"})

        assert mailable.view == "emails.welcome"
        assert mailable.view_data == {"name": "John"}
        assert mailable.text_view == "emails.welcome_text"
        assert mailable.text_view_data == {"name": "John"}

    def test_mailable_to_message(self):
        class TestMailable(Mailable):
            def build_message(self, message: Message) -> None:
                message.with_text("Built body")
                message.with_subject("Test Subject")

        mailable = TestMailable()
        mailable.with_subject("Test Subject")
        mailable.with_from("sender@example.com")
        mailable.with_to("recipient@example.com")

        message = mailable._to_message()
        assert message.subject == "Test Subject"
        assert message.from_email == "sender@example.com"
        assert message.to == ["recipient@example.com"]
        assert message.text == "Built body"  # build_message sets it


class TestMailFake:
    """Tests for MailFake."""

    def setup_method(self):
        reset_mail_fake()

    def teardown_method(self):
        reset_mail_fake()

    def test_get_mail_fake(self):
        fake = get_mail_fake()
        assert isinstance(fake, MailFake)

    def test_record_sent(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope, "TestMailable")
        assert len(fake.sent) == 1
        assert fake.sent[0].mailable_class == "TestMailable"

    def test_record_queued(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_queued(envelope, "TestMailable", "emails", 60)
        assert len(fake.queued) == 1
        assert fake.queued[0].queue == "emails"
        assert fake.queued[0].delay == 60

    def test_assert_sent_count(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        fake.record_sent(envelope)
        fake.assert_sent(2)

    def test_assert_sent_count_fails(self):
        fake = get_mail_fake()
        with pytest.raises(AssertionError):
            fake.assert_sent(1)

    def test_assert_sent_callback(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test Subject",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        fake.assert_sent(callback=lambda e: e.subject == "Test Subject")

    def test_assert_sent_callback_fails(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test Subject",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        with pytest.raises(AssertionError):
            fake.assert_sent(callback=lambda e: e.subject == "Other Subject")

    def test_assert_not_sent(self):
        fake = get_mail_fake()
        fake.assert_not_sent()

    def test_assert_not_sent_fails(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        with pytest.raises(AssertionError):
            fake.assert_not_sent()

    def test_assert_queued(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_queued(envelope)
        fake.assert_queued(1)

    def test_assert_queued_callback(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Queued Subject",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_queued(envelope)
        fake.assert_queued(callback=lambda e: e.subject == "Queued Subject")

    def test_assert_not_queued(self):
        fake = get_mail_fake()
        fake.assert_not_queued()

    def test_assert_sent_to(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=["cc@example.com"],
            bcc=["bcc@example.com"],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        fake.assert_sent_to("recipient@example.com")
        fake.assert_sent_to("cc@example.com")
        fake.assert_sent_to("bcc@example.com")

    def test_assert_sent_to_fails(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        with pytest.raises(AssertionError):
            fake.assert_sent_to("other@example.com")

    def test_assert_queued_to(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_queued(envelope)
        fake.assert_queued_to("recipient@example.com")

    def test_assert_sent_with_subject(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Specific Subject",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        fake.assert_sent_with_subject("Specific Subject")

    def test_assert_queued_with_subject(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Queued Subject",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_queued(envelope)
        fake.assert_queued_with_subject("Queued Subject")

    def test_reset(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        fake.record_queued(envelope)
        fake.reset()
        assert len(fake.sent) == 0
        assert len(fake.queued) == 0

    def test_get_sent_queued(self):
        fake = get_mail_fake()
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=[],
            bcc=[],
            subject="Test",
            text="Hello",
            html=None,
            attachments=[],
            headers={},
            metadata={},
        )
        fake.record_sent(envelope)
        fake.record_queued(envelope)
        assert len(fake.get_sent()) == 1
        assert len(fake.get_queued()) == 1


class TestMailManagerFake:
    """Tests for MailManager fake integration."""

    def test_fake_transport(self):
        config = MailConfig(default="fake", from_email="test@example.com")
        manager = MailManager(config=config)
        fake = manager.fake()
        assert isinstance(fake, ArrayTransport)

    def test_assert_sent_using_fake_transport(self):
        from laravelpy_mail.manager import MailManager
        from laravelpy_mail.message import Message
        config = MailConfig(default="array", from_email="test@example.com")
        config.transports["array"] = {"driver": "array"}
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(subject="Test", from_email="sender@example.com", to=["recipient@example.com"], text="Hello")
        manager.send(message, transport="array")
        manager.assert_sent(1)

    def test_assert_not_sent(self):
        config = MailConfig(default="array", from_email="test@example.com")
        manager = MailManager(config=config)
        fake = manager.fake()
        manager.assert_not_sent()

    def test_assert_not_sent_fails(self):
        from laravelpy_mail.manager import MailManager
        from laravelpy_mail.message import Message
        config = MailConfig(default="array", from_email="test@example.com")
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(subject="Test", from_email="sender@example.com", to=["recipient@example.com"], text="Hello")
        manager.send(message, transport="array")
        with pytest.raises(AssertionError):
            manager.assert_not_sent()

    def test_reset(self):
        from laravelpy_mail.manager import MailManager
        config = MailConfig(default="array", from_email="test@example.com")
        manager = MailManager(config=config)
        fake = manager.fake()
        message = Message(subject="Test", from_email="sender@example.com", to=["recipient@example.com"], text="Hello")
        manager.send(message, transport="array")
        manager.reset()
        manager.assert_not_sent()


class TestEnvelope:
    """Tests for Envelope dataclass."""

    def test_envelope_creation(self):
        envelope = Envelope(
            message=Message(),
            from_email="sender@example.com",
            from_name="Sender",
            to=["recipient@example.com"],
            cc=["cc@example.com"],
            bcc=["bcc@example.com"],
            subject="Test",
            text="Hello",
            html="<p>Hello</p>",
            attachments=[],
            headers={"X-Custom": "value"},
            metadata={"key": "value"},
        )
        assert envelope.from_email == "sender@example.com"
        assert envelope.from_name == "Sender"
        assert envelope.to == ["recipient@example.com"]
        assert envelope.cc == ["cc@example.com"]
        assert envelope.bcc == ["bcc@example.com"]
        assert envelope.subject == "Test"
        assert envelope.text == "Hello"
        assert envelope.html == "<p>Hello</p>"
        assert envelope.headers["X-Custom"] == "value"
        assert envelope.metadata["key"] == "value"