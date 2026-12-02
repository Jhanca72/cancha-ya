"""Modelo de reservas y unicidad de horarios activos."""

from datetime import datetime

from sqlalchemy import Index, text

from canchaya.extensions import db


class Reserva(db.Model):
    __tablename__ = "reservas"
    __table_args__ = (
        Index(
            "uq_reserva_activa_cancha_fecha_hora",
            "cancha_id",
            "fecha",
            "hora_inicio",
            unique=True,
            sqlite_where=text("estado = 'activa'"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    cancha_id = db.Column(db.Integer, db.ForeignKey("canchas.id"), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="activa")
    precio_total = db.Column(db.Numeric(10, 2), nullable=False)
    fecha_creacion = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    usuario = db.relationship("Usuario", back_populates="reservas")
    cancha = db.relationship("Cancha", back_populates="reservas")

    def __repr__(self):
        return f"<Reserva {self.id}: cancha {self.cancha_id}>"
