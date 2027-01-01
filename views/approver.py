from flask import Blueprint, request, render_template, abort

from flask_login import login_required
from login_helpers import roles_required
from extensions import db
from models.event import Event, EventStatus
from models.user import User
#from views.events import send_email
from models.user import UserRole
from extensions import cal, my_email
import os
import hmac

approver_bp = Blueprint("approver", __name__, url_prefix="/approver")

@approver_bp.route("/event_cancel", methods=["GET", "POST"])
@roles_required(UserRole.APPROVER, UserRole.ADMIN)
@login_required
def event_cancel(event_id = None):
    if event_id is None:
        event_id = request.form.get("event_id")
    statement = (
        db.select(Event, User.first_name)
        .outerjoin(User, Event.user_id == User.id).where(Event.id == event_id)
    )
    #statement = db.select(Event).where(Event.id == event_id)
    event = db.session.execute(statement).scalars().first()
    print(f"{event=}")
    # we should not have gotten here otherwise, but always good to check
    if event.status == EventStatus.PENDING_CANCELED:
        url = event.url
        print(f"{url=}", flush=True)
        cal_event = cal.get_event(url)
        cal.delete_event(cal_event)
        event.status = EventStatus.CANCELED
        event.url = None    # this is important to avoid orphan events
        db.session.commit()

        # send an email
        subject = "Event booking cancellation"
        message = 'Your event has been canceled.'
        status = 'Cancelled.'
        my_email.send_email(event, subject, message, status)

        return list_events()

@approver_bp.route("/event_modify", methods=["GET", "POST"])
@roles_required(UserRole.APPROVER, UserRole.ADMIN)
@login_required
def event_modify(event = None):
    data = request.form
    event_id = data.get("event_id")
    print(f"data={data}", flush=True)

    event_id = request.form.get("event_id")
    # get the event and make updates
    statement = db.select(Event).where(Event.id == event_id)
    event = db.session.execute(statement).scalars().first()

    cal_event = cal.get_event(event.url)
    print(f"{cal_event=}", flush=True)
    with cal_event.edit_icalendar_component() as comp:
        if event.previous_dtstart != "":
            del comp["DTSTART"]
            comp.add("DTSTART", event.dtstart)
            event.previous_dtstart = None

        if event.previous_dtend != "":
            del comp["DTEND"]
            comp.add("DTEND", event.dtend)
            event.previous_dtend = None
    event.status = EventStatus.CONFIRMED
    cal_event.save()
    db.session.commit()
    # date change needs a little more work
    # send an email
    subject = "Event booking modification"
    message = 'Your event has been modified as per your changes.'
    status = 'Confirmed'
    my_email.send_email(event, subject, message, status)
    return list_events()

@approver_bp.route("/event_confirm", methods=["GET", "POST"])
@roles_required(UserRole.APPROVER, UserRole.ADMIN)
@login_required
def event_confirm(event = None):
    """
    Confirm an event, add to calendar, update database, and send confirmation email.
    :param event:
    :return:
    """
    if event is None:
        event_id = request.form.get("event_id")
        statement = db.select(Event).where(Event.id == event_id)
        event = db.session.execute(statement).scalars().first()

    event.status = EventStatus.CONFIRMED

    #upload to calendar
    desc = f"{event.contact_name}, {event.contact_phone}\nCost{event.cost}"
    ret = cal.create_event(event.summary, event.dtstart, event.dtend, desc)
    event.url = ret.canonical_url
    db.session.commit()

    #update the status
    #event.status = EventStatus.CONFIRMED

    # get the info to push to the calendar
    #dtstart = event.dtstart
    #dtend = event.dtend
    #summary = event.summary
    #desc = event.description

    #url = cal.create_event(summary, dtstart, dtend, "filler description")

    # Now let's send the confirmation email to requestor and contact if applicable.
    subject = "Event booking confirmation"
    message = 'Your event has been confirmed!'
    status = ''
    my_email.send_email(event,subject, message, status)
    #return render_template("calendar.html")
    return list_events()


@approver_bp.route("/events", methods=["GET", "POST"])
@roles_required(UserRole.APPROVER, UserRole.ADMIN)
@login_required
def list_events():
    """
    List all events

    """

    if request.is_json:
        data = request.get_json()
        user_id_list = data.get("user_id_list")
    else:
        data = request.form

    #statement = db.select(Event)
    statement = (
        db.select(Event, User.first_name, User.last_name).where(Event.status != EventStatus.CANCELED)
        .outerjoin(User, Event.user_id == User.id)
    )
    #if user_id_list:
    #    statement = statement.where(Event.user_id.in_(user_id_list))

    statement = statement.order_by(Event.user_id)
    all_events = db.session.execute(statement).all()
    for event in all_events:
        print(f"{event.__str__()}")
    return render_template("events_approver.html", all_events=all_events)

@approver_bp.route("/event_curl", methods=["GET", "POST"])
@roles_required(UserRole.ADMIN)
@login_required
def event_curl():
    auth = request.authorization
    expected_user = os.environ.get("CRON_USER", "")
    expected_pass = os.environ.get("CRON_PASS", "")

    if (
            not auth
            or not expected_user
            or not expected_pass
            or not hmac.compare_digest(auth.username or "", expected_user)
            or not hmac.compare_digest(auth.password or "", expected_pass)
    ):
        abort(401)
    return "hello from curl!"


@approver_bp.route("/event_view", methods=["GET", "POST"])
@roles_required(UserRole.APPROVER, UserRole.ADMIN)
@login_required
def event_view():

    event_id = request.form.get("event_id")

    #Get the event from the database
    statement = db.select(Event).where(Event.id == event_id)
    event = db.session.execute(statement).scalars().first()

    # silence warnings
    action_route = None
    action_name = None

    if event.status == EventStatus.PENDING:
        action_route = "event_confirm"
        action_name = "Confirm"
    elif event.status == EventStatus.CONFIRMED or event.status == EventStatus.CANCELED:
        action_route = "list_events"
        action_name = "Back"
    elif event.status == EventStatus.MODIFIED:
        action_route = "event_modify"
        action_name = "Confirm"
    elif event.status == EventStatus.PENDING_CANCELED:
        action_route = "event_cancel"
        action_name = "Confirm"
    #return f"{action_route=}"
    return render_template("event_view.html", event=event, action_route=action_route, action_name=action_name, event_id=event.id)
