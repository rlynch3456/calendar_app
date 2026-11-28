# models/event.py
from extensions import db
import enum

class Event(db.Model):
    __tablename__ = "events"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    suggested_name = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(25), nullable=False)
    previous_status = db.Column(db.String(25), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)


    def __init__(self, name, status, user_id):
        self.name = name
        self.status = status
        self.user_id = user_id





class EventStatu(str, enum.Enum):
    CONFIRMED = "confirmed" # event has been confirmed and in calendar
    PENDING = "pending"     # pending approval from admin
    CANCELED = "canceled"   # event canceled and removed from calendar
    MODIFIED = "modified"   # date/time has been modified waiting for approval
    PENDING_CANCELED = "pending canceled"   # cancellation requested

VALID_STATUS_CHOICES = [status.value for status in EventStatu]
