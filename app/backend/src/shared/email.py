from __future__ import annotations

import asyncio
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Protocol

from src.shared.config import get_settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class OutgoingEmail:
    """Mensaje de texto plano que el sistema puede entregar por SMTP."""

    to: str
    subject: str
    body: str


class EmailNotifier(Protocol):
    def send(self, message: OutgoingEmail) -> None:
        """Entrega un mensaje o levanta una excepción."""


class SMTPEmailNotifier:
    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender: str,
        username: str | None,
        password: str | None,
        starttls: bool,
        timeout: float,
    ) -> None:
        self.host = host
        self.port = port
        self.sender = sender
        self.username = username
        self.password = password
        self.starttls = starttls
        self.timeout = timeout

    def send(self, message: OutgoingEmail) -> None:
        email = EmailMessage()
        email["From"] = self.sender
        email["To"] = message.to
        email["Subject"] = message.subject
        email.set_content(message.body, subtype="plain", charset="utf-8")

        with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as smtp:
            if self.starttls:
                smtp.starttls()
            if self.username:
                smtp.login(self.username, self.password or "")
            smtp.send_message(email)


class DisabledEmailNotifier:
    """Notificador de desarrollo que registra el mensaje sin abrir una conexión."""

    def send(self, message: OutgoingEmail) -> None:
        logger.info(
            "Email deshabilitado; mensaje para %s con asunto %r no enviado",
            message.to,
            message.subject,
        )


def get_email_notifier() -> EmailNotifier:
    settings = get_settings()
    if not settings.email_enabled:
        return DisabledEmailNotifier()

    return SMTPEmailNotifier(
        host=settings.smtp_host,
        port=settings.smtp_port,
        sender=settings.smtp_from,
        username=settings.smtp_user,
        password=(
            settings.smtp_password.get_secret_value()
            if settings.smtp_password is not None
            else None
        ),
        starttls=settings.smtp_starttls,
        timeout=settings.smtp_timeout,
    )


async def send_email_safely(notifier: EmailNotifier, message: OutgoingEmail) -> bool:
    """Envía sin bloquear el event loop y sin romper la operación de negocio."""

    try:
        await asyncio.to_thread(notifier.send, message)
    except Exception:
        logger.exception(
            "No se pudo enviar el email con asunto %r a %s",
            message.subject,
            message.to,
        )
        return False
    return True
