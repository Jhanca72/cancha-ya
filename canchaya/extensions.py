"""Extensiones compartidas por la aplicación."""

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect


db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
login_manager.login_view = "autenticacion.login"
login_manager.login_message = "Inicia sesión para acceder a esta página."
login_manager.login_message_category = "error"


@login_manager.user_loader
def cargar_usuario(usuario_id):
    """Recupera un usuario por su identificador de sesión."""
    from canchaya.models import Usuario

    return db.session.get(Usuario, int(usuario_id))
