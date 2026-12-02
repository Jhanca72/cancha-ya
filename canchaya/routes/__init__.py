"""Rutas HTTP de CanchaYa."""

from canchaya.routes.administracion import administracion
from canchaya.routes.autenticacion import autenticacion
from canchaya.routes.paginas import paginas
from canchaya.routes.panel_reservas import panel_reservas
from canchaya.routes.reservas import reservas

__all__ = [
    "administracion",
    "autenticacion",
    "paginas",
    "panel_reservas",
    "reservas",
]
