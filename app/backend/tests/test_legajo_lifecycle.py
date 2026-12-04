from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.legajos.models import AuditoriaLegajo, Legajo
from tests.helpers import (
    auth_header,
    create_cohort,
    create_legajo_record,
    create_user,
)


async def test_expire_reservations_moves_old_aprobado_and_completado_to_vencido(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
    email_notifier: object,
) -> None:
    cohort = await create_cohort(test_session_factory)
    admin = await create_user(
        test_session_factory,
        email="admin@example.com",
        role="ADMIN_POSGRADO",
    )
    now = datetime.now(UTC)
    expired_approved = await create_legajo_record(
        test_session_factory,
        user=await create_user(test_session_factory, email="expired-approved@example.com"),
        cohort=cohort,
        estado="APROBADO",
        fecha_aprobacion=now - timedelta(days=31),
    )
    expired_completed = await create_legajo_record(
        test_session_factory,
        user=await create_user(test_session_factory, email="expired-completed@example.com"),
        cohort=cohort,
        estado="COMPLETADO",
        fecha_completado=now - timedelta(days=31),
    )
    still_valid = await create_legajo_record(
        test_session_factory,
        user=await create_user(test_session_factory, email="still-valid@example.com"),
        cohort=cohort,
        estado="APROBADO",
        fecha_aprobacion=now - timedelta(days=29),
    )

    response = await client.post(
        "/api/v1/legajos/vencimientos",
        headers=auth_header(admin),
    )

    assert response.status_code == 200
    assert response.json()["vencidos"] == 2
    assert set(response.json()["legajos"]) == {
        str(expired_approved.id),
        str(expired_completed.id),
    }

    async with test_session_factory() as session:
        assert (await session.get(Legajo, expired_approved.id)).estado == "VENCIDO"  # type: ignore[union-attr]
        assert (await session.get(Legajo, expired_completed.id)).estado == "VENCIDO"  # type: ignore[union-attr]
        assert (await session.get(Legajo, still_valid.id)).estado == "APROBADO"  # type: ignore[union-attr]
        audit = await session.scalar(
            select(AuditoriaLegajo).where(
                AuditoriaLegajo.legajo_id == expired_completed.id,
                AuditoriaLegajo.estado_nuevo == "VENCIDO",
            )
        )
        assert audit is not None
        assert "30 días" in (audit.comentario or "")

    assert len(email_notifier.messages) == 2  # type: ignore[attr-defined]
    assert all(
        "Reserva de vacante vencida" in message.subject
        for message in email_notifier.messages  # type: ignore[attr-defined]
    )


async def test_expire_reservations_requires_admin(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    aspirant = await create_user(test_session_factory, email="aspirante@example.com")

    response = await client.post(
        "/api/v1/legajos/vencimientos",
        headers=auth_header(aspirant),
    )

    assert response.status_code == 403


async def test_graduate_legajo_requires_active_state_and_audits(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
    email_notifier: object,
) -> None:
    cohort = await create_cohort(test_session_factory)
    admin = await create_user(
        test_session_factory,
        email="admin@example.com",
        role="ADMIN_POSGRADO",
    )
    active_legajo = await create_legajo_record(
        test_session_factory,
        user=await create_user(test_session_factory, email="active@example.com"),
        cohort=cohort,
        estado="ACTIVO",
    )
    approved_legajo = await create_legajo_record(
        test_session_factory,
        user=await create_user(test_session_factory, email="approved@example.com"),
        cohort=cohort,
        estado="APROBADO",
    )

    invalid = await client.post(
        f"/api/v1/legajos/{approved_legajo.id}/graduar",
        headers=auth_header(admin),
    )
    assert invalid.status_code == 400

    response = await client.post(
        f"/api/v1/legajos/{active_legajo.id}/graduar",
        headers=auth_header(admin),
    )

    assert response.status_code == 200
    assert response.json()["estado"] == "GRADUADO"
    assert response.json()["fecha_graduacion"] is not None

    async with test_session_factory() as session:
        stored = await session.get(Legajo, active_legajo.id)
        assert stored is not None
        assert stored.estado == "GRADUADO"
        assert stored.fecha_graduacion is not None
        audit = await session.scalar(
            select(AuditoriaLegajo).where(
                AuditoriaLegajo.legajo_id == active_legajo.id,
                AuditoriaLegajo.estado_nuevo == "GRADUADO",
            )
        )
        assert audit is not None

    assert len(email_notifier.messages) == 1  # type: ignore[attr-defined]
    assert "Graduación registrada" in email_notifier.messages[0].subject  # type: ignore[attr-defined]


async def test_workflow_can_complete_and_activate_a_legajo(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    cohort = await create_cohort(
        test_session_factory,
        name=f"Cohorte workflow {uuid4()}",
        codigo_carrera="MISI",
        numero_cohorte=1,
    )
    admin = await create_user(
        test_session_factory,
        email="admin@example.com",
        role="ADMIN_POSGRADO",
    )
    legajo = await create_legajo_record(
        test_session_factory,
        user=await create_user(test_session_factory, email="workflow@example.com"),
        cohort=cohort,
        estado="APROBADO",
        fecha_aprobacion=datetime.now(UTC),
    )

    completed = await client.patch(
        f"/api/v1/legajos/{UUID(str(legajo.id))}/estado",
        json={"estado": "COMPLETADO"},
        headers=auth_header(admin),
    )
    assert completed.status_code == 200
    assert completed.json()["estado"] == "COMPLETADO"
    assert completed.json()["fecha_completado"] is not None

    active = await client.patch(
        f"/api/v1/legajos/{UUID(str(legajo.id))}/estado",
        json={"estado": "ACTIVO"},
        headers=auth_header(admin),
    )
    assert active.status_code == 200
    assert active.json()["estado"] == "ACTIVO"
