"""Panel administrativo para consultar y cancelar reservas."""

from datetime import date, datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import case, func, or_
from sqlalchemy.orm import contains_eager

from canchaya.extensions import db
from canchaya.models import Cancha, Reserva, Usuario
from canchaya.routes.autenticacion import admin_requerido


panel_reservas = Blueprint("panel_reservas", __name__)
FILTROS_RESERVAS = ("cancha_id", "desde", "hasta", "estado", "buscar")


def _leer_fecha_filtro(valor, nombre):
    """Parsea una fecha ISO opcional y avisa si el formato no es válido."""
    if not valor:
        return None
    try:
        fecha = date.fromisoformat(valor)
    except ValueError:
        flash(f"La fecha «{nombre}» no tiene un formato válido (AAAA-MM-DD).", "error")
        return None
    if fecha.isoformat() != valor:
        flash(f"La fecha «{nombre}» no tiene un formato válido (AAAA-MM-DD).", "error")
        return None
    return fecha


def _parametros_filtro_desde_formulario():
    """Conserva los filtros actuales al volver de una acción POST."""
    parametros = {
        nombre: request.form.get(nombre, "")
        for nombre in FILTROS_RESERVAS
    }
    parametros["page"] = request.form.get("page", "1")
    return parametros


def _volver_a_lista():
    return redirect(
        url_for(
            "panel_reservas.lista_reservas",
            **_parametros_filtro_desde_formulario(),
        )
    )


@panel_reservas.get("/admin/reservas")
@admin_requerido
def lista_reservas():
    canchas = Cancha.query.order_by(Cancha.id.desc()).all()
    filtros = {nombre: request.args.get(nombre, "") for nombre in FILTROS_RESERVAS}
    filtros["page"] = request.args.get("page", "1")

    consulta = (
        Reserva.query.join(Reserva.usuario)
        .join(Reserva.cancha)
    )

    cancha_seleccionada = ""
    if filtros["cancha_id"]:
        try:
            cancha_id = int(filtros["cancha_id"])
        except ValueError:
            cancha_id = None
        cancha_valida = next(
            (cancha for cancha in canchas if cancha.id == cancha_id),
            None,
        )
        if cancha_valida is None:
            flash("Selecciona una cancha válida.", "error")
        else:
            cancha_seleccionada = str(cancha_valida.id)
            consulta = consulta.filter(Reserva.cancha_id == cancha_valida.id)

    desde = _leer_fecha_filtro(filtros["desde"], "desde")
    hasta = _leer_fecha_filtro(filtros["hasta"], "hasta")
    if desde is not None and hasta is not None and desde > hasta:
        flash("La fecha desde no puede ser posterior a la fecha hasta.", "error")
        desde = None
        hasta = None
    if desde is not None:
        consulta = consulta.filter(Reserva.fecha >= desde)
    if hasta is not None:
        consulta = consulta.filter(Reserva.fecha <= hasta)

    estado_seleccionado = filtros["estado"]
    if estado_seleccionado not in {"", "activa", "cancelada"}:
        flash("Selecciona un estado válido.", "error")
        estado_seleccionado = ""
    elif estado_seleccionado:
        consulta = consulta.filter(Reserva.estado == estado_seleccionado)

    busqueda = filtros["buscar"].strip()
    if busqueda:
        texto_escapado = (
            busqueda.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        patron = f"%{texto_escapado}%"
        consulta = consulta.filter(
            or_(
                Usuario.nombre.ilike(patron, escape="\\"),
                Usuario.correo.ilike(patron, escape="\\"),
            )
        )

    resumen = consulta.with_entities(
        func.count(Reserva.id).label("total_reservas"),
        func.coalesce(
            func.sum(case((Reserva.estado == "activa", 1), else_=0)),
            0,
        ).label("reservas_activas"),
        func.coalesce(
            func.sum(case((Reserva.estado == "cancelada", 1), else_=0)),
            0,
        ).label("reservas_canceladas"),
        func.coalesce(
            func.sum(
                case(
                    (Reserva.estado == "activa", Reserva.precio_total),
                    else_=0,
                )
            ),
            0,
        ).label("ingresos_activos"),
    ).one()

    try:
        pagina = max(1, int(filtros["page"]))
    except ValueError:
        pagina = 1

    paginacion = (
        consulta.options(
            contains_eager(Reserva.usuario),
            contains_eager(Reserva.cancha),
        )
        .order_by(
            Reserva.id.desc(),
        )
        .paginate(page=pagina, per_page=15, error_out=False)
    )

    ahora = datetime.now()
    elementos = []
    for reserva in paginacion.items:
        inicio = datetime.combine(reserva.fecha, reserva.hora_inicio)
        estado_visible = (
            "finalizada"
            if reserva.estado == "activa" and inicio <= ahora
            else reserva.estado
        )
        elementos.append(
            {
                "reserva": reserva,
                "hora_fin": (inicio + timedelta(hours=1)).time(),
                "estado_visible": estado_visible,
                "puede_cancelar": reserva.estado == "activa" and inicio > ahora,
            }
        )

    return render_template(
        "admin_reservas.html",
        elementos=elementos,
        canchas=canchas,
        filtros=filtros,
        cancha_seleccionada=cancha_seleccionada,
        estado_seleccionado=estado_seleccionado,
        resumen=resumen,
        paginacion=paginacion,
        filtros_paginacion={
            nombre: filtros[nombre]
            for nombre in FILTROS_RESERVAS
            if filtros[nombre]
        },
    )


@panel_reservas.post("/admin/reservas/<int:reserva_id>/cancelar")
@admin_requerido
def cancelar_reserva_admin(reserva_id):
    reserva = db.get_or_404(Reserva, reserva_id)
    if reserva.estado == "cancelada":
        flash("La reserva ya está cancelada.", "error")
        return _volver_a_lista()
    if reserva.estado != "activa":
        flash("Solo se pueden cancelar reservas activas.", "error")
        return _volver_a_lista()

    inicio = datetime.combine(reserva.fecha, reserva.hora_inicio)
    if inicio <= datetime.now():
        flash("No se pueden cancelar reservas que ya comenzaron.", "error")
        return _volver_a_lista()

    reserva.estado = "cancelada"
    db.session.commit()
    flash("La reserva se canceló correctamente.", "exito")
    return _volver_a_lista()
