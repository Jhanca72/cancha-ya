"""Pruebas de creación y cancelación de reservas."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from importlib import import_module

import pytest
from werkzeug.security import generate_password_hash

from canchaya.extensions import db
from canchaya.models import Cancha, Reserva, Usuario


def _datos_reserva(cancha_id, fecha, hora):
    return {
        "cancha_id": str(cancha_id),
        "fecha": fecha.isoformat(),
        "hora_inicio": hora,
    }


def test_crear_reserva_guarda_precio_del_momento(
    cliente,
    app,
    usuario_cliente,
    cancha_activa,
    iniciar_sesion,
):
    iniciar_sesion("cliente@prueba.local", "Cliente123!")
    manana = date.today() + timedelta(days=1)

    respuesta = cliente.post(
        "/reservar",
        data=_datos_reserva(cancha_activa, manana, "11:00"),
    )

    assert respuesta.status_code == 302
    assert respuesta.location.endswith("/mis-reservas")
    with app.app_context():
        reserva = Reserva.query.one()
        assert reserva.estado == "activa"
        assert reserva.precio_total == Decimal("25000.00")


def test_visitante_no_puede_reservar(cliente, cancha_activa):
    respuesta = cliente.post(
        "/reservar",
        data=_datos_reserva(
            cancha_activa,
            date.today() + timedelta(days=1),
            "11:00",
        ),
    )
    assert respuesta.status_code == 302
    assert "/login" in respuesta.location


def test_reserva_en_horario_ocupado_se_rechaza(
    cliente,
    app,
    usuario_cliente,
    cancha_activa,
    iniciar_sesion,
):
    manana = date.today() + timedelta(days=1)
    with app.app_context():
        db.session.add(
            Reserva(
                usuario_id=usuario_cliente,
                cancha_id=cancha_activa,
                fecha=manana,
                hora_inicio=time(11),
                estado="activa",
                precio_total=Decimal("25000.00"),
            )
        )
        db.session.commit()
    iniciar_sesion("cliente@prueba.local", "Cliente123!")

    respuesta = cliente.post(
        "/reservar",
        data=_datos_reserva(cancha_activa, manana, "11:00"),
        follow_redirects=True,
    )
    assert "Ese horario ya está ocupado." in respuesta.get_data(as_text=True)


@pytest.mark.parametrize(
    ("fecha", "hora", "mensaje"),
    [
        (date.today() - timedelta(days=1), "11:00", "fecha válida"),
        (date.today() + timedelta(days=1), "07:00", "bloque válido"),
        (date.today() + timedelta(days=1), "22:00", "bloque válido"),
    ],
)
def test_fecha_y_horarios_invalidos_se_rechazan(
    cliente,
    usuario_cliente,
    cancha_activa,
    iniciar_sesion,
    fecha,
    hora,
    mensaje,
):
    iniciar_sesion("cliente@prueba.local", "Cliente123!")
    respuesta = cliente.post(
        "/reservar",
        data=_datos_reserva(cancha_activa, fecha, hora),
        follow_redirects=True,
    )
    assert mensaje in respuesta.get_data(as_text=True)


def test_cancha_inactiva_no_se_puede_reservar(
    cliente,
    usuario_cliente,
    cancha_inactiva,
    iniciar_sesion,
):
    iniciar_sesion("cliente@prueba.local", "Cliente123!")
    respuesta = cliente.post(
        "/reservar",
        data=_datos_reserva(
            cancha_inactiva,
            date.today() + timedelta(days=1),
            "11:00",
        ),
        follow_redirects=True,
    )
    assert "no está activa" in respuesta.get_data(as_text=True)


def test_reservar_de_nuevo_horario_cancelado(
    cliente,
    app,
    usuario_cliente,
    cancha_activa,
    iniciar_sesion,
):
    manana = date.today() + timedelta(days=1)
    with app.app_context():
        db.session.add(
            Reserva(
                usuario_id=usuario_cliente,
                cancha_id=cancha_activa,
                fecha=manana,
                hora_inicio=time(11),
                estado="cancelada",
                precio_total=Decimal("25000.00"),
            )
        )
        db.session.commit()
    iniciar_sesion("cliente@prueba.local", "Cliente123!")

    respuesta = cliente.post(
        "/reservar",
        data=_datos_reserva(cancha_activa, manana, "11:00"),
    )
    assert respuesta.status_code == 302
    with app.app_context():
        assert Reserva.query.filter_by(
            cancha_id=cancha_activa,
            fecha=manana,
            hora_inicio=time(11),
            estado="activa",
        ).count() == 1


@pytest.fixture
def fijar_hora(monkeypatch):
    modulo_reservas = import_module("canchaya.routes.reservas")
    ahora = datetime.combine(date.today(), time(10))

    class FechaHoraFija(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.combine(ahora.date(), ahora.time())

    monkeypatch.setattr(modulo_reservas, "datetime", FechaHoraFija)
    return ahora


def _crear_reserva(app, usuario_id, cancha_id, fecha, hora):
    with app.app_context():
        reserva = Reserva(
            usuario_id=usuario_id,
            cancha_id=cancha_id,
            fecha=fecha,
            hora_inicio=hora,
            estado="activa",
            precio_total=Decimal("25000.00"),
        )
        db.session.add(reserva)
        db.session.commit()
        return reserva.id


def test_cancelacion_valida_y_menor_a_dos_horas(
    cliente,
    app,
    usuario_cliente,
    cancha_activa,
    iniciar_sesion,
    fijar_hora,
):
    reserva_proxima = _crear_reserva(
        app,
        usuario_cliente,
        cancha_activa,
        fijar_hora.date(),
        time(14),
    )
    reserva_cercana = _crear_reserva(
        app,
        usuario_cliente,
        cancha_activa,
        fijar_hora.date(),
        time(11),
    )
    iniciar_sesion("cliente@prueba.local", "Cliente123!")

    respuesta = cliente.post(
        f"/reservas/{reserva_proxima}/cancelar",
        follow_redirects=True,
    )
    assert "se canceló correctamente" in respuesta.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Reserva, reserva_proxima).estado == "cancelada"

    respuesta = cliente.post(
        f"/reservas/{reserva_cercana}/cancelar",
        follow_redirects=True,
    )
    assert "al menos 2 horas" in respuesta.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Reserva, reserva_cercana).estado == "activa"


def test_cliente_no_puede_cancelar_reserva_ajena(
    cliente,
    app,
    usuario_cliente,
    cancha_activa,
    iniciar_sesion,
):
    manana = date.today() + timedelta(days=1)
    with app.app_context():
        otro_usuario = Usuario(
            nombre="Otro cliente",
            correo="otro@prueba.local",
            password_hash=generate_password_hash("Otra123!"),
            rol="cliente",
        )
        db.session.add(otro_usuario)
        db.session.flush()
        reserva = Reserva(
            usuario_id=otro_usuario.id,
            cancha_id=cancha_activa,
            fecha=manana,
            hora_inicio=time(11),
            estado="activa",
            precio_total=Decimal("25000.00"),
        )
        db.session.add(reserva)
        db.session.commit()
        reserva_id = reserva.id
    iniciar_sesion("cliente@prueba.local", "Cliente123!")

    assert cliente.post(f"/reservas/{reserva_id}/cancelar").status_code == 403
