"""Modelo de usuarios del sistema."""

from datetime import datetime

from flask_login import UserMixin

from canchaya.extensions import db


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    correo = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="cliente")
    fecha_registro = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    reservas = db.relationship("Reserva", back_populates="usuario")

    def __repr__(self):
        return f"<Usuario {self.correo}>"
