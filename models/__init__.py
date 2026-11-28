from extensions import db
from models.user import User
from models.event import Event
from models.invitation import RegistrationInvite

# Expose them for clean top-level imports if needed
__all__ = ["db", "User", "Event", "RegistrationInvite"]
