import asyncio
import logging
import smtplib
import ssl
from abc import ABC, abstractmethod
from email.message import EmailMessage
from email.utils import formataddr, parseaddr

from app.core.settings import settings

logger = logging.getLogger("app.notifier")


class Notifier(ABC):
    @abstractmethod
    async def send(self, to: str, text: str, subject: str | None = None) -> None: ...


class EmailNotifier(Notifier):
    """SMTP delivery, configured entirely through SMTP_* variables.

    Moving from Gmail to a university server needs no code changes: fill the variables
    in the backend env file and restart `backend` and `worker`. See MAIL_SETUP.md.
    A server that is not plain SMTP (for example an HTTP mail API) is a new
    `Notifier` implementation, wired in `app/deps/external.py` and `app/worker.py`.
    """

    async def send(self, to: str, text: str, subject: str | None = None) -> None:
        if not settings.SMTP_HOST:
            raise RuntimeError("SMTP is not configured: fill SMTP_* in the backend env file")

        domain = to.rsplit("@", 1)[-1].lower()
        if domain in {d.strip().lower() for d in settings.MAIL_SKIP_DOMAINS.split(",") if d.strip()}:
            raise RuntimeError(f"skipped: {domain} is listed in MAIL_SKIP_DOMAINS")

        msg = EmailMessage()
        # a bare address gets the product name: "StudDocs <address>"
        name, address = parseaddr(settings.SMTP_FROM or settings.SMTP_USER)
        msg["From"] = formataddr((name or settings.APP_NAME, address))
        msg["To"] = to
        msg["Subject"] = subject or f"{settings.APP_NAME}: уведомление деканата"
        msg.set_content(text)

        def _send() -> None:
            context = ssl.create_default_context()
            if settings.SMTP_SECURITY == "ssl":
                client = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10, context=context)
            else:
                client = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
            with client as smtp:
                if settings.SMTP_SECURITY == "starttls":
                    smtp.starttls(context=context)
                if settings.SMTP_USER:
                    smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                smtp.send_message(msg)

        await asyncio.to_thread(_send)


class WhatsAppNotifier(Notifier):
    """Provider is chosen via WHATSAPP_PROVIDER; without one, messages are only logged."""

    async def send(self, to: str, text: str, subject: str | None = None) -> None:
        if not settings.WHATSAPP_PROVIDER:
            logger.info("WhatsApp (stub) to=%s text=%s", to, text)
            return
        raise NotImplementedError(f"WhatsApp provider '{settings.WHATSAPP_PROVIDER}' not implemented")
