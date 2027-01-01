# models/user.py
from flask_login import UserMixin

from extensions import db, bcrypt
import enum

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    first_name = db.Column(db.String(80), unique=False, nullable=False)
    last_name = db.Column(db.String(80), unique=False, nullable=False)
    email = db.Column(db.String(80), unique=False, nullable=False)
    hashed_password = db.Column(db.String(60), unique=False, nullable=False)
    role = db.Column(db.Integer, unique=False, nullable=False)
    is_active = True
    # ----------------------------------------
    # Password handling
    # ----------------------------------------

    def set_password(self, password):
        """Hash password and save it to the model."""

        self.hashed_password = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

    def check_password(self, password):
        """Verify supplied password against stored hash."""

        return bcrypt.check_password_hash(
            self.hashed_password,
            password
        )

    def get_name(self):
        return self.username

    def get_id(self):
        return self.id

    #def login_user(self):
    #    self.is_active = True
    #    self.is_authenticated = True



class UserRole(str, enum.Enum):
    ADMIN = 'admin'
    APPROVER = 'approver'
    USER = 'user'
    GUEST = 'guest'

VALID_ROLES = [role.value for role in UserRole]
