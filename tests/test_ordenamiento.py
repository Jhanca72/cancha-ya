"""Pruebas para el orden global descendente por identificador."""

from datetime import date, time, timedelta
from decimal import Decimal

from canchaya.extensions import db
from canchaya.models import Cancha, Reserva


def test_listas_ordenadas_por_id_descendente(
    cliente,
    app,
    usuario_cliente,
    usuario_admin,
    iniciar_sesion,
):
    with app.app_context():
        cancha_1 = Cancha(
            nombre="Cancha ID 1",
            tipo="Fútbol 5",
            precio_hora=Decimal("10.00"),
            activa=True,
        )
        cancha_2 = Cancha(
            nombre="Cancha ID 2",
            tipo="Vóley",
            precio_hora=Decimal("20.00"),
            activa=True,
        )
        cancha_3 = Cancha(
            nombre="Cancha ID 3 inactiva",
            tipo="Básquet",
            precio_hora=Decimal("30.00"),
            activa=False,
        )
        db.session.add_all([cancha_1, cancha_2, cancha_3])
        db.session.flush()
        manana = date.today() + timedelta(days=1)
        db.session.add_all(
            [
                Reserva(
                    usuario_id=usuario_cliente,
                    cancha_id=cancha_1.id,
                    fecha=manana + timedelta(days=10),
                    hora_inicio=time(10),
                    estado="activa",
                    precio_total=Decimal("10.00"),
                ),
                Reserva(
                    usuario_id=usuario_cliente,
                    cancha_id=cancha_2.id,
                    fecha=manana,
                    hora_inicio=time(10),
                    estado="activa",
                    precio_total=Decimal("20.00"),
                ),
                Reserva(
                    usuario_id=usuario_cliente,
                    cancha_id=cancha_3.id,
                    fecha=manana,
                    hora_inicio=time(11),
                    estado="cancelada",
                    precio_total=Decimal("30.00"),
                ),
                Reserva(
                    usuario_id=usuario_cliente,
                    cancha_id=cancha_1.id,
                    fecha=date.today() - timedelta(days=1),
                    hora_inicio=time(11),
                    estado="activa",
                    precio_total=Decimal("10.00"),
                ),
            ]
        )
        db.session.commit()

    iniciar_sesion("cliente@prueba.local", "Cliente123!")
    inicio = cliente.get("/").get_data(as_text=True)
    assert "Cancha ID 3 inactiva" not in inicio
    assert inicio.index("Cancha ID 2") < inicio.index("Cancha ID 1")

    mis_reservas = cliente.get("/mis-reservas").get_data(as_text=True)
    assert mis_reservas.index("Cancha ID 2") < mis_reservas.index("Cancha ID 1")
    assert "Cancha ID 3 inactiva" in mis_reservas
    historial = mis_reservas[mis_reservas.index('id="titulo-historial"') :]
    assert historial.index("Cancha ID 1") < historial.index("Cancha ID 3 inactiva")

    cliente.post("/logout")
    iniciar_sesion("admin@prueba.local", "Admin123!")
    canchas_admin = cliente.get("/admin/canchas").get_data(as_text=True)
    assert canchas_admin.index("Cancha ID 3 inactiva") < canchas_admin.index("Cancha ID 2")
    reservas_admin = cliente.get("/admin/reservas").get_data(as_text=True)
    assert reservas_admin.index("Cancha ID 3 inactiva") < reservas_admin.index("Cancha ID 2")
