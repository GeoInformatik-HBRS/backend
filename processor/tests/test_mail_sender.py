import smtplib
import logging

import pytest

from src.bootstrap.settings import SmtpSettings
from src.use_cases.mail_sender import SendForwardMessageUseCase, ForwardingError
from src.models.attachment import Attachment

class FakeSMTP:
    """Replaces smtplib.SMTP for testing"""
    def __init__(self, error: Exception | None = None, fail_on_connect: bool = False) -> None:
        self.host = None
        self.port = None
        self.timeout = None
        self.messages = []
        self._error = error
        self._fail_on_connect = fail_on_connect

    def __call__(self, host, port, timeout) -> "FakeSMTP":
        self.host = host
        self.port = port
        self.timeout = timeout

        if self._fail_on_connect and self._error is not None:
            raise self._error
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False
    
    def send_message(self, msg):
        if self._error is not None and not self._fail_on_connect:
            raise self._error
        self.messages.append(msg)


def test_sends_message_with_attachments(monkeypatch) -> None:
    # arrange
    monkeypatch.setenv("SMTP_MODE", "smtp")
    monkeypatch.setenv("SMTP_HOST", "smtp.localhost")
    monkeypatch.setenv("SMTP_PORT", "2525")
    monkeypatch.setenv("SMTP_FROM", "noreply@localhost")

    fake = FakeSMTP()
    photo1 = Attachment(filename="photo1.jpg", data=b"jpeg-data", content_type="image/jpeg")
    photo2 = Attachment(filename="photo2.png", data=b"png-data", content_type="image/png")
    attachments = [photo1, photo2]
    usecase = SendForwardMessageUseCase(fake)

    subject = "Neue Meldung: Straßenschäden"
    body = "Eine neue Meldung über einen Straßenschaden ist über das Meldeportal eingegangen."
    to = "to@localhost"

    # act
    usecase.execute(subject, body, to, attachments)

    # assert
    assert fake.host == "smtp.localhost"
    assert fake.port == 2525
    assert len(fake.messages) == 1

    msg = fake.messages[0]

    assert msg["Subject"] == subject
    assert msg.get_body().get_content() == body + "\n"
    assert msg["To"] == to
    assert msg["From"] == "noreply@localhost"

    att_list = list(msg.iter_attachments())
    assert len(att_list) == 2
    assert att_list[0].get_content_type() == "image/jpeg"
    assert att_list[0].get_filename() == "photo1.jpg"
    assert att_list[0].get_content() == b"jpeg-data"
    assert att_list[1].get_content_type() == "image/png"
    assert att_list[1].get_filename() == "photo2.png"
    assert att_list[1].get_content() == b"png-data"


@pytest.mark.parametrize("error, fail_on_connect", [(smtplib.SMTPException("rejected"), False), (OSError("refused"), True)])
def test_raises_error_on_failed_delivery(monkeypatch, error, fail_on_connect) -> None:
    # arrange
    monkeypatch.setenv("SMTP_MODE", "smtp")
    monkeypatch.setenv("SMTP_HOST", "smtp.localhost")
    fake = FakeSMTP(error=error, fail_on_connect=fail_on_connect)
    usecase = SendForwardMessageUseCase(fake)

    subject = "Neue Meldung: Straßenschäden"
    body = "Eine neue Meldung über einen Straßenschaden ist über das Meldeportal eingegangen."
    to = "to@localhost"

    # act
    with pytest.raises(ForwardingError) as exc_info:
        usecase.execute(subject, body, to)

    # assert
    assert exc_info.value.__cause__ is error
    assert len(fake.messages) == 0


def test_only_logs_in_log_mode(monkeypatch, caplog) -> None:
    # arrange
    monkeypatch.setenv("SMTP_MODE", "log")
    monkeypatch.setenv("SMTP_HOST", "smtp.localhost")
    caplog.set_level(logging.INFO)

    fake = FakeSMTP()
    usecase = SendForwardMessageUseCase(fake)

    subject = "Neue Meldung: Straßenschäden"
    body = "Eine neue Meldung über einen Straßenschaden ist über das Meldeportal eingegangen."
    to = "to@localhost"

    # act
    usecase.execute(subject, body, to)

    # assert
    assert fake.host is None
    assert len(fake.messages) == 0
    assert "email was NOT sent" in caplog.text
    assert subject in caplog.text
    assert to in caplog.text


def test_uses_given_settings(monkeypatch) -> None:
    # arrange: settings passed in win over the environment (log mode there)
    monkeypatch.setenv("SMTP_MODE", "log")
    settings = SmtpSettings(
        smtp_mode="smtp", smtp_host="mailpit", smtp_port=1025, smtp_from="noreply@example.test", smtp_timeout=3
    )
    fake = FakeSMTP()
    usecase = SendForwardMessageUseCase(fake, settings=settings)

    # act
    usecase.execute("Betreff", "Text", "to@example.test")

    # assert
    assert (fake.host, fake.port, fake.timeout) == ("mailpit", 1025, 3)
    assert fake.messages[0]["From"] == "noreply@example.test"


def test_default_timeout_is_ten_seconds(monkeypatch) -> None:
    monkeypatch.setenv("SMTP_MODE", "smtp")
    monkeypatch.setenv("SMTP_HOST", "smtp.localhost")
    fake = FakeSMTP()

    SendForwardMessageUseCase(fake).execute("Betreff", "Text", "to@example.test")

    assert fake.timeout == 10
