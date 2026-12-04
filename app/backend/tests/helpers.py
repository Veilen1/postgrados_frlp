from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.auth.security import create_access_token, hash_password
from src.cohortes.models import Cohorte
from src.legajos.models import Documento, Legajo
from src.shared.models import User

PASSWORD = "Correct-Horse-Battery-42"


async def create_user(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    email: str,
    role: str = "ASPIRANTE",
    nombre: str = "Valentin",
    apellido: str = "Garcia",
) -> User:
    user = User(
        email=email,
        password_hash=hash_password(PASSWORD),
        nombre=nombre,
        apellido=apellido,
        rol=role,
    )
    async with session_factory() as session:
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user


async def create_cohort(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    open_for_registration: bool = True,
    name: str | None = None,
    codigo_carrera: str | None = None,
    numero_cohorte: int | None = None,
    ultimo_numero_legajo: int = 0,
) -> Cohorte:
    cohort = Cohorte(
        id=uuid4(),
        anio=2026,
        nombre=name or f"Cohorte {uuid4()}",
        carrera="Maestría en Ingeniería en Sistemas de Información",
        codigo_carrera=codigo_carrera,
        numero_cohorte=numero_cohorte,
        ultimo_numero_legajo=ultimo_numero_legajo,
        tipo_carrera="Especializacion",
        abierta=open_for_registration,
        fecha_inicio=date(2026, 3, 1),
    )
    async with session_factory() as session:
        session.add(cohort)
        await session.commit()
        await session.refresh(cohort)
    return cohort


def auth_header(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user)}"}


def valid_payload(cohort_id: UUID, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "cohorte_id": str(cohort_id),
        "dni": "30123456",
        "titulo": "Ingeniero en Sistemas",
        "universidad": "UTN FRLP",
        "anio_egreso": 2025,
        "solicita_beca": False,
    }
    payload.update(overrides)
    return payload


async def create_api_legajo(
    client: AsyncClient,
    user: User,
    cohort: Cohorte,
    **overrides: Any,
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/legajos",
        json=valid_payload(cohort.id, **overrides),
        headers=auth_header(user),
    )
    assert response.status_code == 201
    return response.json()


async def upload_required_documents(
    session_factory: async_sessionmaker[AsyncSession],
    legajo_id: UUID | str,
    *types: str,
) -> None:
    legajo_id = UUID(str(legajo_id))
    async with session_factory() as session:
        session.add_all(
            [
                Documento(
                    id=uuid4(),
                    legajo_id=legajo_id,
                    tipo=document_type,
                    path_storage=f"legajos/{legajo_id}/{document_type.lower()}.pdf",
                    nombre_original=f"{document_type.lower()}.pdf",
                    checksum_sha256="a" * 64,
                    tamanio_bytes=128,
                )
                for document_type in types
            ]
        )
        await session.commit()


async def create_legajo_record(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    user: User,
    cohort: Cohorte,
    estado: str,
    fecha_aprobacion: datetime | None = None,
    fecha_completado: datetime | None = None,
    dni: str | None = None,
) -> Legajo:
    legajo = Legajo(
        id=uuid4(),
        usuario_id=user.id,
        cohorte_id=cohort.id,
        dni=dni or str(uuid4().int)[:8],
        apellido=user.apellido,
        nombre=user.nombre,
        email=user.email,
        estado=estado,
        fecha_aprobacion=fecha_aprobacion,
        fecha_completado=fecha_completado,
        semaforo="VERDE",
    )
    async with session_factory() as session:
        session.add(legajo)
        await session.commit()
        await session.refresh(legajo)
    return legajo
