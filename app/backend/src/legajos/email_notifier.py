from __future__ import annotations

from enum import StrEnum

from src.legajos.email_templates import (
    approval_email,
    confirmation_email,
    expiration_email,
    graduation_email,
    observation_email,
)
from src.legajos.models import Legajo
from src.shared.email import EmailNotifier, OutgoingEmail, send_email_safely


class LegajoEmailEvent(StrEnum):
    CONFIRMACION = "CONFIRMACION"
    OBSERVACION = "OBSERVACION"
    APROBACION = "APROBACION"
    VENCIMIENTO = "VENCIMIENTO"
    GRADUACION = "GRADUACION"


def build_legajo_email(
    legajo: Legajo,
    event: LegajoEmailEvent,
    *,
    motivo: str | None = None,
) -> OutgoingEmail:
    if event is LegajoEmailEvent.CONFIRMACION:
        return confirmation_email(legajo)
    if event is LegajoEmailEvent.OBSERVACION:
        if not motivo:
            raise ValueError("La observación requiere un motivo para notificar al aspirante")
        return observation_email(legajo, motivo)
    if event is LegajoEmailEvent.APROBACION:
        return approval_email(legajo)
    if event is LegajoEmailEvent.VENCIMIENTO:
        return expiration_email(legajo)
    if event is LegajoEmailEvent.GRADUACION:
        return graduation_email(legajo)
    raise ValueError(f"Evento de email no soportado: {event}")


async def notify_legajo(
    notifier: EmailNotifier | None,
    legajo: Legajo,
    event: LegajoEmailEvent,
    *,
    motivo: str | None = None,
) -> bool:
    if notifier is None:
        return False
    message = build_legajo_email(legajo, event, motivo=motivo)
    return await send_email_safely(notifier, message)
