"""Gestión administrativa de las canchas deportivas."""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from canchaya.extensions import db
from canchaya.models import Cancha
from canchaya.routes.autenticacion import admin_requerido


administracion = Blueprint("administracion", __name__)
TIPOS_CANCHA = ("Fútbol 5", "Vóley", "Básquet")


def _tipo_para_formulario(cancha):
    """Adapta los tipos guardados al formato de las opciones del formulario."""
    if cancha is None:
        return ""
    return next(
        (tipo for tipo in TIPOS_CANCHA if tipo.casefold() == cancha.tipo.casefold()),
        cancha.tipo,
    )


def _datos_formulario(cancha=None):
    """Valida los datos enviados y conserva el formulario si hay errores."""
    nombre = request.form.get("nombre", "").strip()
    tipo = request.form.get("tipo", "").strip()
    precio_texto = request.form.get("precio_hora", "").strip()
    activa = request.form.get("activa") in {"on", "1", "true"}

    if not nombre or not tipo or not precio_texto:
        flash("Completa todos los campos obligatorios.", "error")
        return None

    if tipo not in TIPOS_CANCHA:
        flash("Selecciona un tipo de cancha válido.", "error")
        return None

    existente = Cancha.query.filter(
        db.func.lower(Cancha.nombre) == nombre.lower(),
        Cancha.id != cancha.id if cancha is not None else db.true(),
    ).first()
    if existente is not None:
        flash("Ya existe una cancha con ese nombre.", "error")
        return None

    try:
        precio = Decimal(precio_texto)
    except InvalidOperation:
        flash("El precio por hora debe ser un número válido mayor que cero.", "error")
        return None

    if not precio.is_finite() or precio <= 0:
        flash("El precio por hora debe ser un número válido mayor que cero.", "error")
        return None

    return {
        "nombre": nombre,
        "tipo": tipo,
        "precio_hora": precio,
        "activa": activa,
    }


@administracion.get("/admin")
@admin_requerido
def inicio_administracion():
    return redirect(url_for("administracion.lista_canchas"))


@administracion.get("/admin/canchas")
@admin_requerido
def lista_canchas():
    canchas = Cancha.query.order_by(Cancha.id.desc()).all()
    return render_template("admin_canchas.html", canchas=canchas)


@administracion.route("/admin/canchas/nueva", methods=["GET", "POST"])
@admin_requerido
def nueva_cancha():
    if request.method == "POST":
        datos = _datos_formulario()
        if datos is not None:
            cancha = Cancha(**datos)
            db.session.add(cancha)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("Ya existe una cancha con ese nombre.", "error")
            else:
                flash("La cancha se creó correctamente.", "exito")
                return redirect(url_for("administracion.lista_canchas"))

    return render_template(
        "formulario_cancha.html",
        cancha=None,
        tipos_cancha=TIPOS_CANCHA,
        tipo_seleccionado=request.form.get("tipo", ""),
        titulo="Nueva cancha",
    )


@administracion.route("/admin/canchas/<int:cancha_id>/editar", methods=["GET", "POST"])
@admin_requerido
def editar_cancha(cancha_id):
    cancha = db.get_or_404(Cancha, cancha_id)

    if request.method == "POST":
        datos = _datos_formulario(cancha)
        if datos is not None:
            for campo, valor in datos.items():
                setattr(cancha, campo, valor)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("Ya existe una cancha con ese nombre.", "error")
            else:
                flash("La cancha se actualizó correctamente.", "exito")
                return redirect(url_for("administracion.lista_canchas"))

    return render_template(
        "formulario_cancha.html",
        cancha=cancha,
        tipos_cancha=TIPOS_CANCHA,
        tipo_seleccionado=request.form.get("tipo", _tipo_para_formulario(cancha)),
        titulo="Editar cancha",
    )


@administracion.post("/admin/canchas/<int:cancha_id>/estado")
@admin_requerido
def cambiar_estado_cancha(cancha_id):
    cancha = db.get_or_404(Cancha, cancha_id)
    cancha.activa = not cancha.activa
    db.session.commit()
    estado = "activada" if cancha.activa else "desactivada"
    flash(f"La cancha fue {estado}.", "exito")
    return redirect(url_for("administracion.lista_canchas"))
