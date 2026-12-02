"""Crea datos de demostración para CanchaYa."""

import argparse
from datetime import date, time, timedelta
from decimal import Decimal

from werkzeug.security import generate_password_hash

from canchaya import create_app
from canchaya.extensions import db
from canchaya.models import Cancha, Reserva, Usuario


CONTRASENA_ADMIN = "Admin123!"
CONTRASENA_CLIENTE = "Cliente123!"

USUARIOS_DE_PRUEBA = (
    {
        "nombre": "Administración CanchaYa",
        "correo": "admin@canchaya.local",
        "contrasena": CONTRASENA_ADMIN,
        "rol": "admin",
    },
    {
        "nombre": "Cliente Uno",
        "correo": "cliente@canchaya.local",
        "contrasena": CONTRASENA_CLIENTE,
        "rol": "cliente",
    },
    {
        "nombre": "Cliente Dos",
        "correo": "cliente2@canchaya.local",
        "contrasena": CONTRASENA_CLIENTE,
        "rol": "cliente",
    },
    {
        "nombre": "Cliente Tres",
        "correo": "cliente3@canchaya.local",
        "contrasena": CONTRASENA_CLIENTE,
        "rol": "cliente",
    },
    {
        "nombre": "Cliente Cuatro",
        "correo": "cliente4@canchaya.local",
        "contrasena": CONTRASENA_CLIENTE,
        "rol": "cliente",
    },
    {
        "nombre": "Cliente Cinco",
        "correo": "cliente5@canchaya.local",
        "contrasena": CONTRASENA_CLIENTE,
        "rol": "cliente",
    },
)

CANCHAS_DE_EJEMPLO = (
    {
        "nombre": "Fútbol 5 Norte",
        "tipo": "Fútbol 5",
        "precio_hora": Decimal("25000.00"),
        "activa": True,
    },
    {
        "nombre": "Fútbol 5 Sur",
        "tipo": "Fútbol 5",
        "precio_hora": Decimal("28000.00"),
        "activa": True,
    },
    {
        "nombre": "Fútbol 5 Este",
        "tipo": "Fútbol 5",
        "precio_hora": Decimal("27000.00"),
        "activa": False,
    },
    {
        "nombre": "Vóley Central",
        "tipo": "Vóley",
        "precio_hora": Decimal("18000.00"),
        "activa": True,
    },
    {
        "nombre": "Vóley Sur",
        "tipo": "Vóley",
        "precio_hora": Decimal("19000.00"),
        "activa": True,
    },
    {
        "nombre": "Básquet Parque",
        "tipo": "Básquet",
        "precio_hora": Decimal("22000.00"),
        "activa": True,
    },
)

DESPLAZAMIENTOS_DIAS = (-5, -2, 0, 1, 3, 7)


def sembrar_datos(reiniciar=False, aplicacion=None):
    """Carga ejemplos sin duplicarlos; reiniciar borra antes las tablas."""
    app = aplicacion if aplicacion is not None else create_app()
    with app.app_context():
        if reiniciar:
            db.drop_all()
        db.create_all()

        usuarios = {}
        for datos in USUARIOS_DE_PRUEBA:
            usuario = Usuario.query.filter_by(correo=datos["correo"]).first()
            if usuario is None:
                usuario = Usuario(correo=datos["correo"])
                db.session.add(usuario)

            usuario.nombre = datos["nombre"]
            usuario.rol = datos["rol"]
            usuario.password_hash = generate_password_hash(datos["contrasena"])
            usuarios[datos["correo"]] = usuario

        canchas = {}
        for datos in CANCHAS_DE_EJEMPLO:
            cancha = Cancha.query.filter_by(nombre=datos["nombre"]).first()
            if cancha is None:
                cancha = Cancha(nombre=datos["nombre"])
                db.session.add(cancha)

            cancha.tipo = datos["tipo"]
            cancha.precio_hora = datos["precio_hora"]
            cancha.activa = datos["activa"]
            canchas[datos["nombre"]] = cancha

        db.session.flush()
        clientes = [
            usuario
            for usuario in usuarios.values()
            if usuario.rol == "cliente"
        ]
        canchas_activas = [
            cancha for cancha in canchas.values() if cancha.activa
        ]
        reservas_creadas = 0
        hoy = date.today()

        for grupo, desplazamiento in enumerate(DESPLAZAMIENTOS_DIAS):
            fecha = hoy + timedelta(days=desplazamiento)
            for indice_cancha, cancha in enumerate(canchas_activas):
                hora = time(8 + ((indice_cancha * 3 + grupo * 2) % 14))
                reserva_existente = Reserva.query.filter_by(
                    cancha_id=cancha.id,
                    fecha=fecha,
                    hora_inicio=hora,
                ).first()
                if reserva_existente is not None:
                    continue

                indice_reserva = grupo * len(canchas_activas) + indice_cancha
                cliente = clientes[(indice_reserva + grupo) % len(clientes)]
                estado = "cancelada" if indice_reserva % 4 == 0 else "activa"
                db.session.add(
                    Reserva(
                        usuario_id=cliente.id,
                        cancha_id=cancha.id,
                        fecha=fecha,
                        hora_inicio=hora,
                        estado=estado,
                        precio_total=cancha.precio_hora,
                    )
                )
                reservas_creadas += 1

        db.session.commit()

        print("Base de datos lista.")
        print(f"Reservas de ejemplo añadidas en esta ejecución: {reservas_creadas}")
        print("Credenciales de prueba:")
        for datos in USUARIOS_DE_PRUEBA:
            print(
                f"  {datos['rol']}: {datos['correo']} / "
                f"{datos['contrasena']}"
            )


def main():
    parser = argparse.ArgumentParser(description="Carga ejemplos de CanchaYa.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="borra y recrea todas las tablas antes de sembrar los ejemplos",
    )
    argumentos = parser.parse_args()
    sembrar_datos(reiniciar=argumentos.reset)


if __name__ == "__main__":
    main()
