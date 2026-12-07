from __future__ import annotations

from src.legajos.models import Legajo
from src.shared.email import OutgoingEmail

_SIGNATURE = """

Sistema de Posgrado - UTN Facultad Regional La Plata
Este mensaje fue generado automáticamente; no respondas a esta dirección.
"""


def _full_name(legajo: Legajo) -> str:
    return f"{legajo.nombre} {legajo.apellido}".strip()


def _cohorte_label(legajo: Legajo) -> str:
    cohorte = legajo.cohorte
    return f"{cohorte.carrera} - {cohorte.nombre}"


def confirmation_email(legajo: Legajo) -> OutgoingEmail:
    referencia = legajo.numero_legajo or str(legajo.id)
    return OutgoingEmail(
        to=legajo.email,
        subject="Preinscripción recibida - Sistema de Posgrado UTN FRLP",
        body=(
            f"Hola {_full_name(legajo)}:\n\n"
            "Recibimos tu preinscripción y ya quedó registrada para revisión.\n\n"
            f"Carrera y cohorte: {_cohorte_label(legajo)}\n"
            f"Referencia del trámite: {referencia}\n"
            f"DNI informado: {legajo.dni}\n\n"
            'Podés seguir el estado desde la sección "Mi legajo". '
            "Si tu legajo queda observado, vas a recibir un correo con el motivo y "
            "las instrucciones para corregirlo."
            f"{_SIGNATURE}"
        ),
    )


def observation_email(legajo: Legajo, motivo: str) -> OutgoingEmail:
    referencia = legajo.numero_legajo or str(legajo.id)
    return OutgoingEmail(
        to=legajo.email,
        subject="Observación en tu preinscripción - Sistema de Posgrado UTN FRLP",
        body=(
            f"Hola {_full_name(legajo)}:\n\n"
            "Revisamos tu preinscripción y necesitamos que corrijas la siguiente observación:\n\n"
            f"{motivo}\n\n"
            f"Carrera y cohorte: {_cohorte_label(legajo)}\n"
            f"Referencia del trámite: {referencia}\n\n"
            'Ingresá a la sección "Mi legajo", actualizá lo solicitado y volvé a enviar '
            "la preinscripción para que podamos continuar con la revisión."
            f"{_SIGNATURE}"
        ),
    )


def approval_email(legajo: Legajo) -> OutgoingEmail:
    referencia = legajo.numero_legajo or str(legajo.id)
    return OutgoingEmail(
        to=legajo.email,
        subject="Preinscripción aprobada - Sistema de Posgrado UTN FRLP",
        body=(
            f"Hola {_full_name(legajo)}:\n\n"
            "Tu preinscripción fue aprobada. Ya contás con un legajo académico.\n\n"
            f"Número de legajo: {legajo.numero_legajo}\n"
            f"Carrera y cohorte: {_cohorte_label(legajo)}\n"
            f"Referencia del trámite: {referencia}\n\n"
            "A partir de ahora vas a poder ingresar como alumno con tu cuenta habitual. "
            "La matriculación y la graduación se registran desde la administración del posgrado."
            f"{_SIGNATURE}"
        ),
    )


def expiration_email(legajo: Legajo) -> OutgoingEmail:
    referencia = legajo.numero_legajo or str(legajo.id)
    return OutgoingEmail(
        to=legajo.email,
        subject="Reserva de vacante vencida - Sistema de Posgrado UTN FRLP",
        body=(
            f"Hola {_full_name(legajo)}:\n\n"
            "La reserva de vacante asociada a tu preinscripción venció porque transcurrieron "
            "30 días sin que se registrara la matriculación.\n\n"
            f"Carrera y cohorte: {_cohorte_label(legajo)}\n"
            f"Referencia del trámite: {referencia}\n\n"
            "Comunicate con la coordinación del posgrado para consultar las alternativas "
            "disponibles para tu situación."
            f"{_SIGNATURE}"
        ),
    )


def graduation_email(legajo: Legajo) -> OutgoingEmail:
    referencia = legajo.numero_legajo or str(legajo.id)
    return OutgoingEmail(
        to=legajo.email,
        subject="Graduación registrada - Sistema de Posgrado UTN FRLP",
        body=(
            f"Hola {_full_name(legajo)}:\n\n"
            "Registramos la finalización de tu carrera de posgrado.\n\n"
            f"Número de legajo: {referencia}\n"
            f"Carrera y cohorte: {_cohorte_label(legajo)}\n\n"
            "¡Felicitaciones! La coordinación del posgrado continuará con la entrega de "
            "la documentación correspondiente."
            f"{_SIGNATURE}"
        ),
    )
