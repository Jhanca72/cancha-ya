"""Pruebas de selección de la configuración por entorno."""

import pytest

from canchaya import create_app


def test_configuracion_de_produccion_usa_clave_explicita(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "clave-segura-de-prueba")

    app = create_app()

    assert app.config["DEBUG"] is False
    assert app.config["SECRET_KEY"] == "clave-segura-de-prueba"


def test_configuracion_desconocida_falla_con_error_claro(monkeypatch):
    monkeypatch.setenv("APP_ENV", "otro-entorno")

    with pytest.raises(ValueError, match="APP_ENV debe ser"):
        create_app()
