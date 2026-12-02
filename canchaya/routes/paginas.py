"""Páginas públicas de CanchaYa."""

from flask import Blueprint, render_template

from canchaya.models import Cancha


paginas = Blueprint("paginas", __name__)


@paginas.get("/")
def inicio():
    canchas = Cancha.query.filter_by(activa=True).order_by(Cancha.id.desc()).all()
    return render_template("inicio.html", canchas=canchas)
