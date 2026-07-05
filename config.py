"""
config.py
----------
Centralized configuration for the Rising Waters Flask application.
"""

import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class BaseConfig:
    """Shared configuration across all environments."""

    # --- Core Flask ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    JSON_SORT_KEYS = False

    # --- SQLAlchemy ---
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    # --- Session / Auth ---
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=7)

    # --- File paths ---
    ML_DIR = os.path.join(BASE_DIR, "ml")
    DATASET_DIR = os.path.join(ML_DIR, "dataset")
    SAVED_MODELS_DIR = os.path.join(ML_DIR, "saved_models")
    MODEL_PATH = os.path.join(SAVED_MODELS_DIR, "model.pkl")
    METADATA_PATH = os.path.join(SAVED_MODELS_DIR, "metadata.json")

    # --- Pagination ---
    HISTORY_PAGE_SIZE = 10


class DevelopmentConfig(BaseConfig):
    DEBUG = True

    # Always use the database inside the project folder
    SQLALCHEMY_DATABASE_URI = (
        f"sqlite:///{os.path.join(BASE_DIR, 'flood_prediction.db')}"
    )


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


class ProductionConfig(BaseConfig):
    DEBUG = False

    SQLALCHEMY_DATABASE_URI = (
        os.environ.get(
            "DATABASE_URL",
            f"sqlite:///{os.path.join(BASE_DIR, 'flood_prediction.db')}",
        )
    )

    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development")
    return config_by_name.get(env, DevelopmentConfig)