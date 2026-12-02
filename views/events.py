# views/events.py
import json
import sys

from flask import Blueprint, request, jsonify, render_template, flash
from flask_login import login_required, current_user
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError
from extensions import my_email
from extensions import db
from login_helpers import roles_required
from models.event import Event, VALID_STATUS_CHOICES, EventStatus
from models.user import UserRole
events_bp = Blueprint("events", __name__, url_prefix="/events")
from datetime import datetime, time
from extensions import cal
from zoneinfo import ZoneInfo

def send_email(event, message:str):
    """
    Send an email about the event taking into account the status
    :param event:
    :return:
    """
    event_data = event.to_dict()
    print(event_data, flush=True)
    to_list = []
    to_list.append(repr(current_user.email).strip("'\""))
    to_list.append(repr(event_data.get('contact_email')).strip("'\""))
    html_body = f"""\
    <!DOCTYPE html>
    <html>
      <body style="font-family: Arial, sans-serif; color: #333333; line-height: 1.6;">
        <h2 style="color: #0056b3;">Good day,</h2>
        <p>{message}</p>
        <p>
        Summary: {event_data.get('summary')}</br>
        Contact Name: {event_data.get('contact_name')}</br>
        Contact Email: {event_data.get('contact_email')}</br>
        Contact Phone: {event_data.get('contact_phone')}</br>
        Cost: {event_data.get('cost')}</br>
        Date: {event_data.get('date')}</br>
        Start Time: {event_data.get('dtstart').strftime("%I:%M %p").lstrip("0")}</br>
        End Time: {event_data.get('dtend').strftime("%I:%M %p").lstrip("0")}</br></br>
        This request has been sent to the administrator, you will receive confirmation of status change.
        </p>
      </body>
    </html>
    """
    my_email.create_and_send_email("test email", {"To": to_list}, html_body)

def event_confirm(event):
    """
    Confirm an event, add to calendar, update database, and send confirmation email.
    :param event:
    :return:
    """

@events_bp.route("/event_add", methods=["GET", "POST"])
@login_required
@roles_required(UserRole.USER, UserRole.ADMIN)
def event_add():

    if request.method == "GET":
        return render_template("event_add_modify.html", action="event_add")
    else:

        if request.is_json:
            data = request.get_json()
        else:
            data = request.form

        summary = data.get("event_summary")
        name = data.get("name")
        email = data.get("email")
        phone = data.get("phone")
        date = data.get("date")
        print(f'{date=}', flush=True)
        start_time = data.get("start_time")
        print(f'{start_time=}', flush=True)
        end_time = data.get("end_time")
        status = EventStatus.PENDING# is the status valid?
        user_id = current_user.id
        cost = data.get("cost")

        start_dt = datetime.fromisoformat(f'{date}T{start_time}')
        print(f'{start_dt=}', flush=True)
        end_dt = datetime.fromisoformat(f'{date}T{end_time}')
        new_event = Event(summary, status, user_id, date, start_dt, end_dt)
        new_event.contact_name = name
        new_event.contact_email = email
        new_event.contact_phone = phone
        new_event.cost = cost
        #db.session.add(new_event)
        #db.session.commit()


        # as a test, upload to the calendar.  This will be done when status is changed
        dt = datetime.fromisoformat(date)

        # let's do some error checking
        error = False
        if not new_event.contact_email == "":
            error_email, str = my_email.validate_email(new_event.contact_email)
            if error_email == False:
                flash(f"{new_event.contact_email} {str}")
                error = True
        if not end_dt >= start_dt:
            flash(f"end time {end_dt.strftime("%H:%M %p")} is earlier than start time {start_dt.strftime("%H:%M %p")}")
            error = True
        if error:
            return render_template("error.html")

        parsed_time = time.fromisoformat(start_time)
        full_start_dt = datetime.combine(dt.date(), parsed_time).astimezone(ZoneInfo("UTC"))
        parsed_time = time.fromisoformat(end_time)
        full_end_dt = datetime.combine(dt.date(), parsed_time).astimezone(ZoneInfo("UTC"))
        desc = f'Contact Info {name}, {email}, {phone}\nCost:{cost}'
        new_event.date = dt.strftime("%B %d, %Y")
        url = cal.create_event(summary, full_start_dt, full_end_dt, desc)

        try:
            new_event.url = url
            db.session.add(new_event)
            db.session.commit()
            # let's send a test email
            message = 'Thank you for your booking request, you will find the details below.'
            send_email(new_event, message)

            return render_template("event_confirmation.html", event_data=new_event, message=message)
        except SQLAlchemyError as e:
            db.session.rollback()
            return jsonify({"error": "Could not save event"}), 500




@events_bp.route("/list", methods=["GET", "POST"])
@login_required
@roles_required(UserRole.USER, UserRole.ADMIN)
def list_events():
    print(f'{current_user.role=}')
    if request.is_json:
        data = request.get_json()
        user_id_list = data.get("user_id_list")
    else:
        data = request.form

    statement = db.select(Event)

    if user_id_list:
        statement = statement.where(Event.user_id.in_(user_id_list))

    statement = statement.order_by(Event.user_id)
    all_events = db.session.execute(statement).scalars().all()

    for event in all_events:
        print(event.name, event.user_id)

    return render_template("events.html", all_events=all_events)

@events_bp.route("/event_status_change_bulk", methods=["POST"])
@roles_required(UserRole.ADMIN)
def event_status_change_bulk():

    """
    It is assumed that this request will be coming from another route, so there is little error checking.

    For example, we only check that the new status is valid, but not if any record already has this status.

    # A list of updates specifying the primary key ('id') and target values.
    # sample JSON with updates.  Typically, will be used for bulk confirmations or cancels.


    updated_records = [
        {"id": 1, "status": "confirmed"},
        {"id": 2, "status": "confirmed"},
        {"id": 3, "status": "confirmed"},
    ]
    """

    data = request.get_json()

    for event in data:
        if event['status'] not in VALID_STATUS_CHOICES:
            return jsonify({"error": "Invalid status code(s)"}), 400

    # Passing the list directly to session.execute matches rows by primary key
    try:
        db.session.execute(update(Event), data)
        db.session.commit()
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({"message": "Event status changed successfully"}), 200

@events_bp.route("/event_status_change_request", methods=["POST"])
@roles_required(UserRole.GUEST, UserRole.ADMIN)
def event_status_change_request():
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    status = data.get("status")
    event_id = data.get("id")
    print(data, flush=True)
    if not status in VALID_STATUS_CHOICES:
        return jsonify({"error": "Invalid status code"}), 400

    statement = db.select(Event).where(Event.id == event_id)
    event = db.session.execute(statement).scalars().first()
    if event:
        previous_status = event.status
        if previous_status == status:
            return jsonify({"message": "Event status unchanged"}), 400
        event.status = status
        event.previous_status = event.status
        db.session.commit()
        return jsonify({"message": "Status Change", "Old Status": previous_status, "New Status": event.status}), 200
    else:
        return jsonify({"error": "Event not found"}), 404


@events_bp.route("/event_status_change", methods=["POST"])
@roles_required(UserRole.ADMIN)
def event_status_change():
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    print(data, flush=True)

    status = data.get("status")
    print(status, flush=True)
    event_id = data.get("id")
    print(event_id, flush=True)
    if not status in VALID_STATUS_CHOICES:
        return jsonify({"error": "Invalid status code"}), 400

    statement = db.select(Event).where(Event.id == event_id)
    event = db.session.execute(statement).scalars().first()
    if event:
        old_status = event.status
        if old_status == status:
            return jsonify({"message": "Event status unchanged"}), 400
        event.status = status
        db.session.commit()
        return jsonify({"message": "Status Change", "Old Status": old_status, "New Status": event.status}), 200
    else:
        return jsonify({"error": "Event not found"}), 404



@events_bp.route("/events_list_mine", methods=["GET"])
@roles_required(UserRole.USER, UserRole.ADMIN)
def events_list_mine():

    statement = (
        db.select(Event)
        .where(Event.user_id == current_user.id)
        .order_by(Event.id)
    )
    all_events = db.session.execute(statement).scalars().all()
    print(type(all_events), flush=True)
    return render_template("events.html", all_events=all_events)

@events_bp.route("/event_modify", methods=["GET", "POST"])
@roles_required(UserRole.USER, UserRole.ADMIN)
def modify_event():
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    user_id = current_user.id
    event_id = data.get("event_id")

    if request.method == "POST":
        name = data.get("name")

    statement = db.select(Event).where(Event.id == event_id)
    event = db.session.execute(statement).scalars().first()

    if request.method == "POST" and event is not None:
        event.name = name
        db.session.commit()
        return jsonify({"message": "Event updated", "name": event.name})

    return jsonify(f'event.name {event.name}')


