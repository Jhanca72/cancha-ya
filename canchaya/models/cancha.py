"""Modelo de canchas deportivas."""

from canchaya.extensions import db


class Cancha(db.Model):
    __tablename__ = "canchas"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    tipo = db.Column(db.String(40), nullable=False)
    precio_hora = db.Column(db.Numeric(10, 2), nullable=False)
    activa = db.Column(db.Boolean, nullable=False, default=True)

    reservas = db.relationship("Reserva", back_populates="cancha")

    def __repr__(self):
        return f"<Cancha {self.nombre}>"
