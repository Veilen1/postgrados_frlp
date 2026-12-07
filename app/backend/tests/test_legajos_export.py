from datetime import date
from io import BytesIO
from uuid import uuid4

import pytest
from httpx import AsyncClient
from openpyxl import load_workbook
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.auth.security import create_access_token, hash_password
from src.cohortes.models import Cohorte
from src.legajos.models import Legajo
from src.shared.models import User

PASSWORD = "Correct-Horse-Battery-42"


async def _create_user(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    email: str,
    role: str,
    nombre: str = "Lucio",
    apellido: str = "Angel",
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


async def _create_cohort(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    anio: int = 2026,
    nombre: str,
    carrera: str,
    codigo_carrera: str,
    numero_cohorte: int = 1,
) -> Cohorte:
    cohort = Cohorte(
        id=uuid4(),
        anio=anio,
        nombre=nombre,
        carrera=carrera,
        codigo_carrera=codigo_carrera,
        numero_cohorte=numero_cohorte,
        ultimo_numero_legajo=0,
        tipo_carrera="Maestria",
        abierta=True,
        fecha_inicio=date(2026, 4, 1),
    )
    async with session_factory() as session:
        session.add(cohort)
        await session.commit()
        await session.refresh(cohort)
    return cohort


async def _create_legajo(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    user: User,
    cohort: Cohorte,
    dni: str,
    estado: str,
    numero_legajo: str | None = None,
    solicita_beca: bool = False,
    tipo_beca: str | None = None,
) -> Legajo:
    legajo = Legajo(
        id=uuid4(),
        usuario_id=user.id,
        cohorte_id=cohort.id,
        dni=dni,
        apellido=user.apellido,
        nombre=user.nombre,
        email=user.email,
        estado=estado,
        numero_legajo=numero_legajo,
        solicita_beca=solicita_beca,
        tipo_beca=tipo_beca,
    )
    async with session_factory() as session:
        session.add(legajo)
        await session.commit()
        await session.refresh(legajo)
    return legajo


def _auth_header(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user)}"}


@pytest.mark.asyncio
async def test_export_legajos_excel_generates_formatted_workbook(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    admin = await _create_user(
        test_session_factory,
        email="admin.export@posgrado.frlp.utn.edu.ar",
        role="ADMIN_POSGRADO",
    )
    asp1 = await _create_user(
        test_session_factory,
        email="sofia.benitez@example.com",
        role="ALUMNO",
        nombre="Sofía",
        apellido="Benítez",
    )
    asp2 = await _create_user(
        test_session_factory,
        email="mateo.quiroga@example.com",
        role="ASPIRANTE",
        nombre="Mateo",
        apellido="Quiroga",
    )
    cohort = await _create_cohort(
        test_session_factory,
        nombre="Cohorte 2026 - Sistemas",
        carrera="Maestría en Ingeniería en Sistemas de Información",
        codigo_carrera="MSIS",
    )
    await _create_legajo(
        test_session_factory,
        user=asp1,
        cohort=cohort,
        dni="38940112",
        estado="APROBADO",
        numero_legajo="26-MSIS-01-001",
        solicita_beca=True,
        tipo_beca="30%",
    )
    await _create_legajo(
        test_session_factory,
        user=asp2,
        cohort=cohort,
        dni="39551204",
        estado="OBSERVADO",
    )

    response = await client.get(
        "/api/v1/legajos/export",
        headers=_auth_header(admin),
    )

    assert response.status_code == 200
    assert (
        response.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert 'attachment; filename="inscriptos-posgrado-' in response.headers["content-disposition"]
    assert response.headers["content-disposition"].endswith('.xlsx"')
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "private, no-store"

    workbook = load_workbook(BytesIO(response.content))
    sheet = workbook["Inscriptos"]
    assert sheet.auto_filter.ref == "A1:J3"
    assert sheet.freeze_panes == "A2"
    assert all(cell.font.bold for cell in sheet[1])
    assert sheet.column_dimensions["B"].width >= 12

    rows = list(sheet.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 2
    by_dni = {row[2]: row for row in rows}
    assert by_dni["38940112"][0] == "26-MSIS-01-001"
    assert by_dni["38940112"][1] == "Benítez, Sofía"
    assert by_dni["38940112"][4] == "APROBADO"
    assert by_dni["38940112"][7] == "Sí"
    assert by_dni["38940112"][8] == "30%"
    assert by_dni["39551204"][0] == "Pendiente"
    assert by_dni["39551204"][7] == "No"
    assert by_dni["39551204"][8] == "-"


@pytest.mark.asyncio
async def test_export_legajos_excel_respects_active_filters_and_cohort_filename(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    superadmin = await _create_user(
        test_session_factory,
        email="super.export@posgrado.frlp.utn.edu.ar",
        role="SUPERADMIN",
    )
    asp1 = await _create_user(
        test_session_factory,
        email="camila.peralta@example.com",
        role="ASPIRANTE",
        nombre="Camila",
        apellido="Peralta",
    )
    asp2 = await _create_user(
        test_session_factory,
        email="bruno.paz@example.com",
        role="ASPIRANTE",
        nombre="Bruno",
        apellido="Paz",
    )
    cohort_sistemas = await _create_cohort(
        test_session_factory,
        nombre="Cohorte 2026 - MSIS",
        carrera="Maestría en Ingeniería en Sistemas",
        codigo_carrera="MSIS",
    )
    cohort_ambiental = await _create_cohort(
        test_session_factory,
        nombre="Cohorte 2026 - EIAM",
        carrera="Especialización en Ingeniería Ambiental",
        codigo_carrera="EIAM",
    )
    await _create_legajo(
        test_session_factory,
        user=asp1,
        cohort=cohort_sistemas,
        dni="40229871",
        estado="ENVIADO",
        solicita_beca=True,
        tipo_beca="50%",
    )
    await _create_legajo(
        test_session_factory,
        user=asp2,
        cohort=cohort_ambiental,
        dni="38123987",
        estado="ENVIADO",
        solicita_beca=False,
    )

    response = await client.get(
        "/api/v1/legajos/export",
        params={
            "cohorte_id": str(cohort_sistemas.id),
            "estado": "ENVIADO",
            "carrera": "maestria en ingenieria en sistemas",
            "q": "peralta",
            "solicita_beca": "true",
        },
        headers=_auth_header(superadmin),
    )

    assert response.status_code == 200
    assert 'filename="inscriptos-cohorte2026-' in response.headers["content-disposition"]

    workbook = load_workbook(BytesIO(response.content))
    sheet = workbook["Inscriptos"]
    rows = list(sheet.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 1
    assert rows[0][2] == "40229871"


@pytest.mark.asyncio
async def test_export_legajos_excel_neutralizes_formula_injection(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    admin = await _create_user(
        test_session_factory,
        email="admin.formula@posgrado.frlp.utn.edu.ar",
        role="ADMIN_POSGRADO",
    )
    aspirant = await _create_user(
        test_session_factory,
        email="formula@example.com",
        role="ASPIRANTE",
        nombre="Test",
        apellido="=SUM(A1:A2)",
    )
    cohort = await _create_cohort(
        test_session_factory,
        nombre="Cohorte Formula",
        carrera="Maestría en Redes",
        codigo_carrera="MRDT",
    )
    await _create_legajo(
        test_session_factory,
        user=aspirant,
        cohort=cohort,
        dni="33000111",
        estado="ENVIADO",
    )

    response = await client.get("/api/v1/legajos/export", headers=_auth_header(admin))
    assert response.status_code == 200

    workbook = load_workbook(BytesIO(response.content))
    sheet = workbook["Inscriptos"]
    row = next(sheet.iter_rows(min_row=2, values_only=True))
    assert row[1] == "'=SUM(A1:A2), Test"


@pytest.mark.asyncio
async def test_export_legajos_excel_enforces_rbac(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    aspirant = await _create_user(
        test_session_factory,
        email="asp.noexport@example.com",
        role="ASPIRANTE",
    )
    docente = await _create_user(
        test_session_factory,
        email="doc.noexport@example.com",
        role="DOCENTE",
    )

    unauth = await client.get("/api/v1/legajos/export")
    assert unauth.status_code == 401

    for forbidden_user in (aspirant, docente):
        resp = await client.get(
            "/api/v1/legajos/export",
            headers=_auth_header(forbidden_user),
        )
        assert resp.status_code == 403
