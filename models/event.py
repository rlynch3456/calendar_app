# models/event.py
from extensions import db
import enum

class Event(db.Model):
    __tablename__ = "events"
    id = db.Column(db.Integer, primary_key=True)
    summary = db.Column(db.String(100), nullable=False)
    date = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(25), nullable=False)
    previous_status = db.Column(db.String(25), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    dtstart = db.Column(db.String(5), nullable=False)
    previous_dtstart = db.Column(db.String(5), nullable=True)
    previous_dtend = db.Column(db.String(5), nullable=True)
    dtend = db.Column(db.String(5), nullable=False)
    caldavid = db.Column(db.String(100), nullable=True)
    contact_name = db.Column(db.String(100), nullable=True)
    contact_email = db.Column(db.String(100), nullable=True)
    contact_phone = db.Column(db.String(100), nullable=True)
    cost = db.Column(db.Integer, nullable=True)




    def __init__(self, summary, status, user_id, date, dtstart, dtend):
        self.summary = summary
        self.status = status
        self.user_id = user_id
        self.dtstart = dtstart
        self.dtend = dtend
        self.date = date
        



    def __str__(self):
        props = ", ".join(f"{k}={v}" for k, v in vars(self).items())
        return f"{self.__class__.__name__}({props})"




class EventStatus(str, enum.Enum):
    CONFIRMED = "confirmed" # event has been confirmed and in calendar
    PENDING = "pending"     # pending approval from admin
    CANCELED = "canceled"   # event canceled and removed from calendar
    MODIFIED = "modified"   # date/time has been modified waiting for approval
    PENDING_CANCELED = "pending canceled"   # cancellation requested

VALID_STATUS_CHOICES = [status.value for status in EventStatus]
