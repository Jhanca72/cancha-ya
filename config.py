"""Configuración por entorno para CanchaYa."""

import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///canchaya.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True


class DevelopmentConfig(Config):
    SECRET_KEY = os.environ.get("SECRET_KEY") or "clave-local-para-desarrollo"
    DEBUG = True


class ProductionConfig(Config):
    SECRET_KEY = os.environ.get("SECRET_KEY")
    DEBUG = False


class TestingConfig(Config):
    SECRET_KEY = os.environ.get("SECRET_KEY") or "clave-solo-para-pruebas"
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL",
        "sqlite:///:memory:",
    )
    TESTING = True
    DEBUG = False
