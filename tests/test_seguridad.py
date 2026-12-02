"""Pruebas de CSRF y páginas de error personalizadas."""

import re

from canchaya import create_app
from config import TestingConfig


def test_csrf_rechaza_post_sin_token_y_acepta_token():
    app = create_app(
        {
            "SECRET_KEY": "clave-csrf-de-prueba",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "TESTING": True,
            "WTF_CSRF_ENABLED": True,
        },
        config_class=TestingConfig,
    )
    with app.app_context():
        from canchaya.extensions import db

        db.create_all()

    client = app.test_client()
    datos = {
        "nombre": "Usuario CSRF",
        "correo": "csrf@prueba.local",
        "contrasena": "Clave123!",
        "confirmacion": "Clave123!",
    }
    assert client.post("/registro", data=datos).status_code == 400

    pagina = client.get("/registro").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', pagina)
    assert token is not None
    datos["csrf_token"] = token.group(1)
    assert client.post("/registro", data=datos).status_code == 302


def test_paginas_personalizadas_403_y_404(cliente, usuario_cliente, iniciar_sesion):
    iniciar_sesion("cliente@prueba.local", "Cliente123!")
    respuesta_403 = cliente.get("/admin/canchas")
    assert respuesta_403.status_code == 403
    assert "Acceso denegado" in respuesta_403.get_data(as_text=True)
    assert "Volver al inicio" in respuesta_403.get_data(as_text=True)
    assert cliente.get("/admin/reservas").status_code == 403

    respuesta_404 = cliente.get("/cancha/999999")
    assert respuesta_404.status_code == 404
    assert "Página no encontrada" in respuesta_404.get_data(as_text=True)
    assert "Volver al inicio" in respuesta_404.get_data(as_text=True)


def test_pagina_personalizada_500():
    app = create_app(
        {
            "SECRET_KEY": "clave-error-de-prueba",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "TESTING": True,
            "PROPAGATE_EXCEPTIONS": False,
            "WTF_CSRF_ENABLED": False,
        },
        config_class=TestingConfig,
    )

    def generar_error():
        raise RuntimeError("error interno de prueba")

    app.add_url_rule("/error-prueba", "error_prueba", generar_error)
    respuesta = app.test_client().get("/error-prueba")
    assert respuesta.status_code == 500
    assert "Ocurrió un error" in respuesta.get_data(as_text=True)
    assert "Volver al inicio" in respuesta.get_data(as_text=True)
