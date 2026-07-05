"""
app.py
------
Application entry point. Uses the Flask "application factory" pattern
(`create_app`) so the app can be constructed differently for development,
testing, and production (e.g. gunicorn calling `app:app` in production,
pytest calling `create_app("testing")` in tests).

Blueprints (routes), the database, and the login manager are all wired up
here. Route modules themselves are added in Phase 4 — this file already
anticipates them via `_register_blueprints` so later phases only need to
uncomment/add imports rather than restructure this file.
"""

import os
from flask import Flask, render_template
from dotenv import load_dotenv

from config import config_by_name
from database import db, login_manager

load_dotenv()


def create_app(env_name: str | None = None) -> Flask:
    env_name = env_name or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config_by_name.get(env_name, config_by_name["development"]))
    print("=" * 60)
    print("DATABASE URI:", app.config["SQLALCHEMY_DATABASE_URI"])
    print("=" * 60)
    _init_extensions(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _ensure_runtime_dirs(app)

    return app


def _init_extensions(app: Flask) -> None:
    db.init_app(app)
    login_manager.init_app(app)

    # Import models so they're registered on db.metadata, then create
    # tables if they don't exist yet (safe no-op if they do).
    with app.app_context():
        from database import models  # noqa: F401
        db.create_all()


def _register_blueprints(app: Flask) -> None:
    """
    Route blueprints are introduced in Phase 4 (Flask backend) and Phase 5
    (authentication). Imports are done lazily inside this function to avoid
    circular imports with the `db` instance.
    """
    try:
        from routes.auth_routes import auth_bp
        from routes.dashboard_routes import dashboard_bp
        from routes.prediction_routes import prediction_bp
        from routes.admin_routes import admin_bp

        app.register_blueprint(auth_bp)
        app.register_blueprint(dashboard_bp)
        app.register_blueprint(prediction_bp)
        app.register_blueprint(admin_bp)
    except ModuleNotFoundError:
        # Expected during Phase 1 — route modules don't exist yet.
        # A minimal index route is registered instead so the app is runnable.
        @app.route("/")
        def index():
            return render_template("base.html", phase="Phase 1: Architecture & Database")


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def not_found(e):
        return {"error": "Not Found", "message": str(e)}, 404

    @app.errorhandler(500)
    def server_error(e):
        return {"error": "Internal Server Error", "message": str(e)}, 500


def _ensure_runtime_dirs(app: Flask) -> None:
    os.makedirs(app.config["SAVED_MODELS_DIR"], exist_ok=True)
    os.makedirs(app.config["DATASET_DIR"], exist_ok=True)


app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", True), host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
