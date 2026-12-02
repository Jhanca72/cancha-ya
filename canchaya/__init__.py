"""Fábrica de la aplicación Flask CanchaYa."""

import os

from flask import Flask, render_template

from config import DevelopmentConfig, ProductionConfig, TestingConfig

from canchaya.extensions import csrf, db, login_manager


def create_app(test_config=None, config_class=None):
    """Crea y configura una instancia de la aplicación."""
    if config_class is None:
        entorno = os.environ.get("APP_ENV", "development").strip().lower()
        configuraciones = {
            "development": DevelopmentConfig,
            "production": ProductionConfig,
            "testing": TestingConfig,
        }
        try:
            config_class = configuraciones[entorno]
        except KeyError as error:
            raise ValueError(
                "APP_ENV debe ser development, testing o production."
            ) from error

    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)

    app.config.from_object(config_class)

    if test_config is not None:
        app.config.update(test_config)

    if test_config is None or "SECRET_KEY" not in test_config:
        if config_class is ProductionConfig:
            app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
        elif config_class is DevelopmentConfig:
            app.config["SECRET_KEY"] = (
                os.environ.get("SECRET_KEY") or "clave-local-para-desarrollo"
            )

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Configura SECRET_KEY antes de iniciar la aplicación.")

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from canchaya.routes import (
        administracion,
        autenticacion,
        paginas,
        panel_reservas,
        reservas,
    )

    app.register_blueprint(paginas)
    app.register_blueprint(autenticacion)
    app.register_blueprint(administracion)
    app.register_blueprint(reservas)
    app.register_blueprint(panel_reservas)

    @app.errorhandler(403)
    def acceso_prohibido(_error):
        return render_template("errores/403.html"), 403

    @app.errorhandler(404)
    def pagina_no_encontrada(_error):
        return render_template("errores/404.html"), 404

    @app.errorhandler(500)
    def error_servidor(_error):
        db.session.rollback()
        return render_template("errores/500.html"), 500

    return app
