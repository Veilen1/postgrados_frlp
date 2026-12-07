from __future__ import annotations

from uuid import uuid4

import pytest

from src.cohortes.models import Cohorte
from src.legajos.email_notifier import (
    LegajoEmailEvent,
    build_legajo_email,
    notify_legajo,
)
from src.legajos.models import Legajo
from src.shared.email import OutgoingEmail, send_email_safely


def _legajo() -> Legajo:
    cohorte = Cohorte(
        id=uuid4(),
        anio=2026,
        nombre="Cohorte 2026",
        carrera="Maestría en Sistemas",
        tipo_carrera="Maestria",
    )
    legajo = Legajo(
        id=uuid4(),
        usuario_id=uuid4(),
        cohorte_id=cohorte.id,
        dni="30123456",
        apellido="Garcia",
        nombre="Valentin",
        email="valentin@example.com",
        estado="ENVIADO",
        numero_legajo="26-MISI-01-001",
    )
    legajo.cohorte = cohorte
    return legajo


@pytest.mark.parametrize(
    ("event", "subject"),
    [
        (LegajoEmailEvent.CONFIRMACION, "Preinscripción recibida"),
        (LegajoEmailEvent.OBSERVACION, "Observación en tu preinscripción"),
        (LegajoEmailEvent.APROBACION, "Preinscripción aprobada"),
        (LegajoEmailEvent.VENCIMIENTO, "Reserva de vacante vencida"),
        (LegajoEmailEvent.GRADUACION, "Graduación registrada"),
    ],
)
def test_build_legajo_email_uses_expected_template(
    event: LegajoEmailEvent,
    subject: str,
) -> None:
    message = build_legajo_email(_legajo(), event, motivo="Falta documentación")

    assert message.to == "valentin@example.com"
    assert subject in message.subject
    assert "Valentin Garcia" in message.body


def test_build_observation_email_requires_reason() -> None:
    with pytest.raises(ValueError, match="motivo"):
        build_legajo_email(_legajo(), LegajoEmailEvent.OBSERVACION)


def test_build_legajo_email_rejects_unknown_event() -> None:
    with pytest.raises(ValueError, match="no soportado"):
        build_legajo_email(_legajo(), "DESCONOCIDO")  # type: ignore[arg-type]


class _FailingNotifier:
    def send(self, _message: OutgoingEmail) -> None:
        raise RuntimeError("SMTP caído")


async def test_send_email_safely_returns_false_when_smtp_fails() -> None:
    message = OutgoingEmail(to="a@example.com", subject="Asunto", body="Cuerpo")

    assert await send_email_safely(_FailingNotifier(), message) is False


async def test_notify_legajo_without_notifier_is_noop() -> None:
    assert await notify_legajo(None, _legajo(), LegajoEmailEvent.CONFIRMACION) is False
