"""
services/auth_service.py
-------------------------
Registration/login business logic, kept separate from the route handlers
so it can be unit-tested without spinning up Flask's request context.
"""

from database import db
from database.models import User, RoleEnum


class AuthService:

    @staticmethod
    def email_taken(email: str) -> bool:
        return User.query.filter_by(email=email.lower().strip()).first() is not None

    @staticmethod
    def register_user(name: str, email: str, password: str, role: RoleEnum = RoleEnum.USER) -> User:
        if AuthService.email_taken(email):
            raise ValueError("An account with this email already exists.")

        user = User(name=name.strip(), email=email.lower().strip(), role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def authenticate(email: str, password: str) -> User | None:
        user = User.query.filter_by(email=email.lower().strip()).first()
        if user and user.is_active and user.check_password(password):
            user.touch_last_login()
            db.session.commit()
            return user
        return None
