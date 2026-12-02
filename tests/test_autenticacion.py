"""Pruebas de registro, inicio y cierre de sesión."""

from werkzeug.security import check_password_hash

from canchaya.extensions import db
from canchaya.models import Usuario


def test_registro_limpia_nombre_y_normaliza_correo(cliente, app):
    respuesta = cliente.post(
        "/registro",
        data={
            "nombre": "  Cliente Nuevo  ",
            "correo": "  CLIENTE.NUEVO@PRUEBA.LOCAL ",
            "contrasena": "Clave123!",
            "confirmacion": "Clave123!",
        },
    )

    assert respuesta.status_code == 302
    with app.app_context():
        usuario = Usuario.query.filter_by(correo="cliente.nuevo@prueba.local").one()
        assert usuario.nombre == "Cliente Nuevo"
        assert usuario.rol == "cliente"
        assert check_password_hash(usuario.password_hash, "Clave123!")


def test_login_correcto_e_incorrecto(
    cliente,
    usuario_cliente,
    iniciar_sesion,
    app,
):
    assert iniciar_sesion("cliente@prueba.local", "Cliente123!").status_code == 302
    assert cliente.get("/mis-reservas").status_code == 200

    cliente.post("/logout")
    respuesta = iniciar_sesion("cliente@prueba.local", "incorrecta")
    assert respuesta.status_code == 200
    assert "Correo o contraseña incorrectos." in respuesta.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Usuario, usuario_cliente) is not None


def test_logout_solo_acepta_post(cliente, usuario_cliente, iniciar_sesion):
    iniciar_sesion("cliente@prueba.local", "Cliente123!")
    assert cliente.get("/logout").status_code == 405
    assert cliente.post("/logout").status_code == 302
