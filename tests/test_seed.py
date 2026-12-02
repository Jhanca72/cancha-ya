"""Pruebas de idempotencia y consistencia del sembrado de ejemplo."""

from datetime import date, time

from werkzeug.security import check_password_hash

from canchaya.extensions import db
from canchaya.models import Cancha, Reserva, Usuario
from seed import CONTRASENA_ADMIN, CONTRASENA_CLIENTE, sembrar_datos


def test_sembrado_repetible_crea_datos_validos(app):
    sembrar_datos(aplicacion=app)
    sembrar_datos(aplicacion=app)

    with app.app_context():
        usuarios = Usuario.query.all()
        canchas = Cancha.query.all()
        reservas = Reserva.query.all()

        assert len(usuarios) == 6
        assert len(canchas) == 6
        assert len(reservas) == 30
        assert sum(usuario.rol == "admin" for usuario in usuarios) == 1
        assert sum(usuario.rol == "cliente" for usuario in usuarios) == 5
        assert sum(not cancha.activa for cancha in canchas) == 1
        assert sum(cancha.tipo == "Fútbol 5" for cancha in canchas) == 3
        assert sum(cancha.tipo == "Vóley" for cancha in canchas) == 2
        assert sum(cancha.tipo == "Básquet" for cancha in canchas) == 1

        admin = Usuario.query.filter_by(correo="admin@canchaya.local").one()
        cliente = Usuario.query.filter_by(correo="cliente@canchaya.local").one()
        assert check_password_hash(admin.password_hash, CONTRASENA_ADMIN)
        assert check_password_hash(cliente.password_hash, CONTRASENA_CLIENTE)

        claves_horario = {
            (reserva.cancha_id, reserva.fecha, reserva.hora_inicio)
            for reserva in reservas
        }
        assert len(claves_horario) == len(reservas)
        assert all(time(8) <= reserva.hora_inicio <= time(21) for reserva in reservas)
        assert all(reserva.cancha.activa for reserva in reservas)
        assert {reserva.estado for reserva in reservas} == {"activa", "cancelada"}
        assert any(reserva.fecha < date.today() for reserva in reservas)
        assert any(reserva.fecha == date.today() for reserva in reservas)
        assert any(reserva.fecha > date.today() for reserva in reservas)


def test_reset_recrea_los_datos_de_ejemplo(app):
    sembrar_datos(aplicacion=app)
    with app.app_context():
        db.session.add(
            Usuario(
                nombre="Usuario temporal",
                correo="temporal@prueba.local",
                password_hash="hash-de-prueba",
                rol="cliente",
            )
        )
        db.session.commit()

    sembrar_datos(reiniciar=True, aplicacion=app)

    with app.app_context():
        assert Usuario.query.count() == 6
        assert Cancha.query.count() == 6
        assert Reserva.query.count() == 30
        assert Usuario.query.filter_by(correo="temporal@prueba.local").first() is None
