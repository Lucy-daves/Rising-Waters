"""
database/models/user.py
------------------------
Users table, per the ER diagram:

    Users(UserID [PK], Name, Email, Password, Role)

Extended with audit timestamps and a relationship to FloodInputData records
(a user can submit many prediction requests / location samples).

Passwords are never stored in plain text. We use Werkzeug's
`generate_password_hash` / `check_password_hash` (PBKDF2-SHA256 by default),
which is industry-standard for a project of this scope and avoids pulling
in an extra dependency such as bcrypt.
"""

from datetime import datetime, timezone
import enum

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from database import db, login_manager


class RoleEnum(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column("UserID", db.Integer, primary_key=True, autoincrement=True)
    name = db.Column("Name", db.String(120), nullable=False)
    email = db.Column("Email", db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column("Password", db.String(255), nullable=False)
    role = db.Column(
        "Role", db.Enum(RoleEnum, native_enum=False), nullable=False, default=RoleEnum.USER
    )

    is_active_flag = db.Column("IsActive", db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        "CreatedAt", db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    last_login_at = db.Column("LastLoginAt", db.DateTime, nullable=True)

    # --- Relationships ---
    flood_inputs = db.relationship(
        "FloodInputData",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    # ------------------------------------------------------------------
    # Flask-Login required properties
    # ------------------------------------------------------------------
    def get_id(self):
        return str(self.user_id)

    @property
    def is_active(self):
        return self.is_active_flag

    @property
    def is_admin(self):
        return self.role == RoleEnum.ADMIN

    # ------------------------------------------------------------------
    # Password helpers
    # ------------------------------------------------------------------
    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def touch_last_login(self) -> None:
        self.last_login_at = datetime.now(timezone.utc)

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "role": self.role.value if isinstance(self.role, RoleEnum) else self.role,
            "is_active": self.is_active_flag,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
        }

    def __repr__(self):
        return f"<User id={self.user_id} email={self.email!r} role={self.role}>"


@login_manager.user_loader
def load_user(user_id: str):
    return User.query.get(int(user_id))
