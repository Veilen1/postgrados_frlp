from __future__ import annotations

from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.main import app
from src.shared.email import OutgoingEmail, get_email_notifier
from tests.helpers import (
    auth_header,
    create_api_legajo,
    create_cohort,
    create_user,
    upload_required_documents,
)


async def _prepare_sent_legajo(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    *,
    cohort: Any,
    email: str = "aspirante@example.com",
) -> tuple[dict[str, Any], Any]:
    user = await create_user(session_factory, email=email)
    legajo = await create_api_legajo(client, user, cohort)
    await upload_required_documents(
        session_factory,
        legajo["id"],
        "DNI",
        "TITULO_GRADO",
    )
    return legajo, user


async def test_send_legajo_sends_confirmation_email(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
    email_notifier: Any,
) -> None:
    cohort = await create_cohort(test_session_factory)
    legajo, user = await _prepare_sent_legajo(
        client,
        test_session_factory,
        cohort=cohort,
    )
    email_notifier.messages.clear()

    response = await client.post(
        f"/api/v1/legajos/{legajo['id']}/enviar",
        headers=auth_header(user),
    )

    assert response.status_code == 200
    assert len(email_notifier.messages) == 1
    message = email_notifier.messages[0]
    assert message.to == user.email
    assert "Preinscripción recibida" in message.subject


async def test_observation_sends_email_with_reason(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
    email_notifier: Any,
) -> None:
    cohort = await create_cohort(test_session_factory)
    legajo, user = await _prepare_sent_legajo(
        client,
        test_session_factory,
        cohort=cohort,
    )
    admin = await create_user(
        test_session_factory,
        email="admin@example.com",
        role="ADMIN_POSGRADO",
    )
    await client.post(
        f"/api/v1/legajos/{legajo['id']}/enviar",
        headers=auth_header(user),
    )
    await client.patch(
        f"/api/v1/legajos/{legajo['id']}/estado",
        json={"estado": "EN_REVISION"},
        headers=auth_header(admin),
    )
    email_notifier.messages.clear()

    response = await client.patch(
        f"/api/v1/legajos/{legajo['id']}/estado",
        json={"estado": "OBSERVADO", "motivo_observacion": "Falta el analítico"},
        headers=auth_header(admin),
    )

    assert response.status_code == 200
    assert len(email_notifier.messages) == 1
    message = email_notifier.messages[0]
    assert "Observación" in message.subject
    assert "Falta el analítico" in message.body


async def test_approval_sends_email_with_legajo_number(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
    email_notifier: Any,
) -> None:
    cohort = await create_cohort(
        test_session_factory,
        name="Maestría MISI 2026",
        codigo_carrera="MISI",
        numero_cohorte=1,
    )
    legajo, user = await _prepare_sent_legajo(
        client,
        test_session_factory,
        cohort=cohort,
    )
    admin = await create_user(
        test_session_factory,
        email="admin@example.com",
        role="ADMIN_POSGRADO",
    )
    await client.post(
        f"/api/v1/legajos/{legajo['id']}/enviar",
        headers=auth_header(user),
    )
    await client.patch(
        f"/api/v1/legajos/{legajo['id']}/estado",
        json={"estado": "EN_REVISION"},
        headers=auth_header(admin),
    )
    email_notifier.messages.clear()

    response = await client.patch(
        f"/api/v1/legajos/{legajo['id']}/estado",
        json={"estado": "APROBADO"},
        headers=auth_header(admin),
    )

    assert response.status_code == 200
    assert len(email_notifier.messages) == 1
    message = email_notifier.messages[0]
    assert "aprobada" in message.subject
    assert "26-MISI-01-001" in message.body


class _FailingNotifier:
    def send(self, _message: OutgoingEmail) -> None:
        raise RuntimeError("SMTP no disponible")


async def test_email_failure_does_not_rollback_the_transition(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    cohort = await create_cohort(test_session_factory)
    legajo, user = await _prepare_sent_legajo(
        client,
        test_session_factory,
        cohort=cohort,
    )
    app.dependency_overrides[get_email_notifier] = lambda: _FailingNotifier()

    response = await client.post(
        f"/api/v1/legajos/{legajo['id']}/enviar",
        headers=auth_header(user),
    )

    assert response.status_code == 200
    assert response.json()["estado"] == "ENVIADO"
