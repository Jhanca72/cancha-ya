"""Fixtures compartidas por las pruebas de CanchaYa."""

from decimal import Decimal

import pytest
from werkzeug.security import generate_password_hash

from canchaya import create_app
from canchaya.extensions import db
from canchaya.models import Cancha, Usuario
from config import TestingConfig


@pytest.fixture
def app():
    aplicacion = create_app(
        {
            "SECRET_KEY": "clave-de-pruebas",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": False,
        },
        config_class=TestingConfig,
    )
    with aplicacion.app_context():
        db.create_all()

    yield aplicacion

    with aplicacion.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def cliente(app):
    return app.test_client()


@pytest.fixture
def usuario_cliente(app):
    with app.app_context():
        usuario = Usuario(
            nombre="Cliente de prueba",
            correo="cliente@prueba.local",
            password_hash=generate_password_hash("Cliente123!"),
            rol="cliente",
        )
        db.session.add(usuario)
        db.session.commit()
        return usuario.id


@pytest.fixture
def usuario_admin(app):
    with app.app_context():
        usuario = Usuario(
            nombre="Admin de prueba",
            correo="admin@prueba.local",
            password_hash=generate_password_hash("Admin123!"),
            rol="admin",
        )
        db.session.add(usuario)
        db.session.commit()
        return usuario.id


@pytest.fixture
def cancha_activa(app):
    with app.app_context():
        cancha = Cancha(
            nombre="Cancha activa de prueba",
            tipo="Fútbol 5",
            precio_hora=Decimal("25000.00"),
            activa=True,
        )
        db.session.add(cancha)
        db.session.commit()
        return cancha.id


@pytest.fixture
def cancha_inactiva(app):
    with app.app_context():
        cancha = Cancha(
            nombre="Cancha inactiva de prueba",
            tipo="Vóley",
            precio_hora=Decimal("18000.00"),
            activa=False,
        )
        db.session.add(cancha)
        db.session.commit()
        return cancha.id


@pytest.fixture
def iniciar_sesion(cliente):
    def iniciar(correo, contrasena):
        return cliente.post(
            "/login",
            data={"correo": correo, "contrasena": contrasena},
        )

    return iniciar
