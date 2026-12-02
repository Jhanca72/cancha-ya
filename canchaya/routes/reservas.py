"""Consulta de disponibilidad y creación de reservas."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from canchaya.extensions import db
from canchaya.models import Cancha, Reserva


reservas = Blueprint("reservas", __name__)
HORAS_DISPONIBLES = tuple(time(hora) for hora in range(8, 22))
DURACION_DIAS_MAXIMA = 30


def _fecha_desde_formulario(valor):
    """Convierte una fecha ISO y devuelve un mensaje si no es válida."""
    try:
        fecha = date.fromisoformat(valor)
    except (TypeError, ValueError):
        return None

    if fecha.isoformat() != valor:
        return None

    hoy = date.today()
    if fecha < hoy or fecha > hoy + timedelta(days=DURACION_DIAS_MAXIMA):
        return None
    return fecha


def _volver_a_disponibilidad(cancha_id, fecha=None):
    """Regresa al calendario conservando el día cuando se pudo validar."""
    parametros = {"cancha_id": cancha_id}
    if fecha is not None:
        parametros["fecha"] = fecha.isoformat()
    return redirect(url_for("reservas.detalle_cancha", **parametros))


@reservas.get("/cancha/<int:cancha_id>")
def detalle_cancha(cancha_id):
    cancha = Cancha.query.filter_by(id=cancha_id, activa=True).first_or_404()
    ahora = datetime.now()
    hoy = ahora.date()
    fecha_texto = request.args.get("fecha")

    if fecha_texto is None:
        fecha = hoy
    else:
        fecha = _fecha_desde_formulario(fecha_texto)
        if fecha is None:
            flash(
                "Selecciona una fecha válida entre hoy y los próximos 30 días.",
                "error",
            )
            fecha = hoy

    reservas_activas = Reserva.query.filter_by(
        cancha_id=cancha.id,
        fecha=fecha,
        estado="activa",
    ).order_by(Reserva.id.desc()).all()
    horas_ocupadas = {reserva.hora_inicio for reserva in reservas_activas}

    bloques = []
    for hora in HORAS_DISPONIBLES:
        if fecha == hoy and hora <= ahora.time():
            estado = "Pasado"
        elif hora in horas_ocupadas:
            estado = "Ocupado"
        else:
            estado = "Libre"
        bloques.append({"hora": hora, "estado": estado})

    return render_template(
        "disponibilidad.html",
        cancha=cancha,
        bloques=bloques,
        fecha=fecha,
        fecha_minima=hoy,
        fecha_maxima=hoy + timedelta(days=DURACION_DIAS_MAXIMA),
    )


@reservas.post("/reservar")
@login_required
def crear_reserva():
    try:
        cancha_id = int(request.form.get("cancha_id", ""))
    except ValueError:
        flash("Selecciona una cancha válida.", "error")
        return redirect(url_for("paginas.inicio"))

    cancha = Cancha.query.filter_by(id=cancha_id, activa=True).first()
    if cancha is None:
        flash("La cancha seleccionada no existe o no está activa.", "error")
        return redirect(url_for("paginas.inicio"))

    fecha = _fecha_desde_formulario(request.form.get("fecha"))
    if fecha is None:
        flash("Selecciona una fecha válida entre hoy y los próximos 30 días.", "error")
        return _volver_a_disponibilidad(cancha.id)

    hora_texto = request.form.get("hora_inicio", "")
    try:
        hora_inicio = time.fromisoformat(hora_texto)
    except (TypeError, ValueError):
        flash("Selecciona un horario válido.", "error")
        return _volver_a_disponibilidad(cancha.id, fecha)

    if (
        hora_inicio.tzinfo is not None
        or hora_inicio.second != 0
        or hora_inicio.microsecond != 0
        or hora_inicio.isoformat(timespec="minutes") != hora_texto
        or hora_inicio not in HORAS_DISPONIBLES
    ):
        flash("El horario debe ser un bloque válido entre las 08:00 y las 21:00.", "error")
        return _volver_a_disponibilidad(cancha.id, fecha)

    ahora = datetime.now()
    if fecha == ahora.date() and hora_inicio <= ahora.time():
        flash("No se pueden reservar horarios que ya comenzaron.", "error")
        return _volver_a_disponibilidad(cancha.id, fecha)

    reserva_existente = Reserva.query.filter_by(
        cancha_id=cancha.id,
        fecha=fecha,
        hora_inicio=hora_inicio,
        estado="activa",
    ).first()
    if reserva_existente is not None:
        flash("Ese horario ya está ocupado.", "error")
        return _volver_a_disponibilidad(cancha.id, fecha)

    reserva = Reserva(
        usuario_id=current_user.id,
        cancha_id=cancha.id,
        fecha=fecha,
        hora_inicio=hora_inicio,
        estado="activa",
        precio_total=Decimal(cancha.precio_hora),
    )
    db.session.add(reserva)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        reserva_existente = Reserva.query.filter_by(
            cancha_id=cancha.id,
            fecha=fecha,
            hora_inicio=hora_inicio,
            estado="activa",
        ).first()
        if reserva_existente is None:
            raise
        flash("Ese horario ya está ocupado.", "error")
        return _volver_a_disponibilidad(cancha.id, fecha)

    flash("La reserva se creó correctamente.", "exito")
    return redirect(url_for("reservas.mis_reservas"))


@reservas.get("/mis-reservas")
@login_required
def mis_reservas():
    reservas_usuario = (
        Reserva.query.filter_by(usuario_id=current_user.id)
        .order_by(Reserva.id.desc())
        .all()
    )
    ahora = datetime.now()
    proximas = []
    historial = []

    for reserva in reservas_usuario:
        inicio = datetime.combine(reserva.fecha, reserva.hora_inicio)
        if reserva.estado == "cancelada":
            estado_visible = "cancelada"
        elif inicio <= ahora:
            estado_visible = "finalizada"
        else:
            estado_visible = "activa"

        elemento = {
            "reserva": reserva,
            "hora_fin": (inicio + timedelta(hours=1)).time(),
            "estado_visible": estado_visible,
            "cancelable": (
                estado_visible == "activa"
                and inicio - ahora >= timedelta(hours=2)
            ),
        }
        if estado_visible == "activa":
            proximas.append(elemento)
        else:
            historial.append(elemento)

    return render_template(
        "mis_reservas.html",
        proximas=proximas,
        historial=historial,
    )


@reservas.post("/reservas/<int:reserva_id>/cancelar")
@login_required
def cancelar_reserva(reserva_id):
    reserva = db.get_or_404(Reserva, reserva_id)
    if reserva.usuario_id != current_user.id:
        abort(403)

    if reserva.estado == "cancelada":
        flash("La reserva ya está cancelada.", "error")
        return redirect(url_for("reservas.mis_reservas"))

    if reserva.estado != "activa":
        flash("Solo se pueden cancelar reservas activas.", "error")
        return redirect(url_for("reservas.mis_reservas"))

    ahora = datetime.now()
    inicio = datetime.combine(reserva.fecha, reserva.hora_inicio)
    if inicio <= ahora:
        flash("No se pueden cancelar reservas pasadas.", "error")
        return redirect(url_for("reservas.mis_reservas"))

    if inicio - ahora < timedelta(hours=2):
        flash("La reserva solo se puede cancelar con al menos 2 horas de anticipación.", "error")
        return redirect(url_for("reservas.mis_reservas"))

    reserva.estado = "cancelada"
    db.session.commit()
    flash("La reserva se canceló correctamente.", "exito")
    return redirect(url_for("reservas.mis_reservas"))
