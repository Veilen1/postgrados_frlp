"""Generación de archivos Excel (.xlsx) para la exportación de legajos."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime
from io import BytesIO
from uuid import UUID

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.legajos.models import Legajo

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

_HEADERS: tuple[str, ...] = (
    "Nº Legajo",
    "Apellido y Nombre",
    "DNI",
    "Email",
    "Estado",
    "Carrera",
    "Cohorte",
    "Solicita Beca",
    "Tipo Beca",
    "Fecha Inscripción",
)


def _sanitize_cell(value: str | None) -> str:
    text = (value or "").strip()
    if text and text[0] in _FORMULA_PREFIXES:
        return f"'{text}"
    return text


def _format_date(value: datetime | None) -> str:
    if value is None:
        return "-"
    return value.strftime("%Y-%m-%d")


def build_export_filename(
    legajos: Sequence[Legajo],
    *,
    cohorte_id: UUID | None = None,
    today: date | None = None,
) -> str:
    current_date = (today or datetime.now(UTC).date()).isoformat()
    if cohorte_id is not None and legajos and legajos[0].cohorte is not None:
        return f"inscriptos-cohorte{legajos[0].cohorte.anio}-{current_date}.xlsx"
    return f"inscriptos-posgrado-{current_date}.xlsx"


def build_legajos_excel(legajos: Sequence[Legajo]) -> bytes:
    workbook = Workbook()
    worksheet = workbook.active
    assert worksheet is not None
    worksheet.title = "Inscriptos"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(fill_type="solid", fgColor="00539C")
    header_alignment = Alignment(horizontal="center", vertical="center")

    worksheet.append(list(_HEADERS))
    for cell in worksheet[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment

    for legajo in legajos:
        cohorte = legajo.cohorte
        row = [
            _sanitize_cell(legajo.numero_legajo or "Pendiente"),
            _sanitize_cell(f"{legajo.apellido}, {legajo.nombre}"),
            _sanitize_cell(legajo.dni),
            _sanitize_cell(legajo.email),
            _sanitize_cell(legajo.estado),
            _sanitize_cell(cohorte.carrera if cohorte is not None else ""),
            _sanitize_cell(cohorte.nombre if cohorte is not None else ""),
            "Sí" if legajo.solicita_beca else "No",
            _sanitize_cell(legajo.tipo_beca) if legajo.tipo_beca else "-",
            _format_date(legajo.fecha_inscripcion or legajo.created_at),
        ]
        worksheet.append(row)

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for col_idx, column_cells in enumerate(worksheet.columns, start=1):
        max_len = max((len(str(cell.value or "")) for cell in column_cells), default=10)
        column_letter = get_column_letter(col_idx)
        worksheet.column_dimensions[column_letter].width = min(max(max_len + 4, 12), 48)

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
