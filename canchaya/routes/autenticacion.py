"""Registro, inicio y cierre de sesión, y acceso administrativo."""

import re
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from canchaya.extensions import db
from canchaya.models import Usuario


autenticacion = Blueprint("autenticacion", __name__)
FORMATO_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def admin_requerido(vista):
    """Limita una vista a usuarios autenticados con rol de administrador."""
    @wraps(vista)
    @login_required
    def vista_protegida(*args, **kwargs):
        if current_user.rol != "admin":
            abort(403)
        return vista(*args, **kwargs)

    return vista_protegida


@autenticacion.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("paginas.inicio"))

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        contrasena = request.form.get("contrasena", "")
        confirmacion = request.form.get("confirmacion", "")

        if not all((nombre, correo, contrasena, confirmacion)):
            flash("Completa todos los campos.", "error")
        elif not FORMATO_CORREO.fullmatch(correo):
            flash("Ingresa un correo electrónico válido.", "error")
        elif Usuario.query.filter_by(correo=correo).first() is not None:
            flash("Ya existe una cuenta registrada con ese correo.", "error")
        elif len(contrasena) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.", "error")
        elif contrasena != confirmacion:
            flash("Las contraseñas no coinciden.", "error")
        else:
            usuario = Usuario(
                nombre=nombre,
                correo=correo,
                password_hash=generate_password_hash(contrasena),
                rol="cliente",
            )
            db.session.add(usuario)
            db.session.commit()
            flash("Tu cuenta fue creada. Ya puedes iniciar sesión.", "exito")
            return redirect(url_for("autenticacion.login"))

    return render_template("registro.html")


@autenticacion.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("paginas.inicio"))

    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        contrasena = request.form.get("contrasena", "")
        usuario = Usuario.query.filter_by(correo=correo).first() if correo else None

        if usuario is None or not check_password_hash(usuario.password_hash, contrasena):
            flash("Correo o contraseña incorrectos.", "error")
        else:
            login_user(usuario)
            flash("Has iniciado sesión correctamente.", "exito")
            return redirect(url_for("paginas.inicio"))

    return render_template("login.html")


@autenticacion.post("/logout")
@login_required
def logout():
    logout_user()
    flash("Has cerrado sesión.", "exito")
    return redirect(url_for("paginas.inicio"))


