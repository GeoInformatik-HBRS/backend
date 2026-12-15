import smtplib
import logging

from collections.abc import Callable
from typing import Any
from email.message import EmailMessage
from src.bootstrap.settings import SmtpSettings
from src.models.attachment import Attachment

logger = logging.getLogger(__name__)

class ForwardingError(Exception):
    """Raised when a message could not be forwarded."""

class SendForwardMessageUseCase:
    def __init__(self, smtp_class: Callable[..., Any] = smtplib.SMTP, settings: SmtpSettings | None = None) -> None:
        self._smtp_class = smtp_class
        self._settings = settings or SmtpSettings()

    def execute(self, subject: str, body: str, to: str, attachments: list[Attachment] | None = None) -> None:
        """Send an email using EmailMessage and smtplib.

        Uses SmtpSettings (SMTP_MODE, SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_TIMEOUT).
        With SMTP_MODE=log nothing is sent; the message is only logged.
        Raises ForwardingError when sending fails.
        """
        settings = self._settings

        # explicit simulation (local development only): nothing is delivered
        if settings.smtp_mode == "log":
            logger.warning(
                "SMTP_MODE=log. Log-only mode: email was NOT sent. Recipient: %s, Subject: %s",
                to,
                subject,
            )
            return

        # create email message
        msg = EmailMessage()

        msg['Subject'] = subject
        msg['To'] = to
        msg['From'] = settings.smtp_from

        msg.set_content(body)

        # add attachments (pydantic model(filename, data, content_type))
        if attachments:
            for attachment in attachments:
                maintype, subtype = attachment.content_type.split("/")
                msg.add_attachment(attachment.data, maintype=maintype, subtype=subtype, filename=attachment.filename)

        # send mail, ForwardingError when failed
        try:
            with self._smtp_class(settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout) as smtp:
                smtp.send_message(msg)
        except (smtplib.SMTPException, OSError) as e:
            raise ForwardingError(f"Sending Mail to {to} failed.") from e
