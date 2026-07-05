"""
database package
-----------------
Exposes a single shared SQLAlchemy `db` instance used across the whole
application (models, services, routes). Keeping the instance here — rather
than instantiating it inside app.py — avoids circular imports between
app.py and the model modules.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"
