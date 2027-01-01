# views/events.py

from flask import Blueprint, request, jsonify, render_template, flash
from flask_login import login_required, current_user
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError
from extensions import my_email
from extensions import db
from login_helpers import roles_required
from zoneinfo import ZoneInfo
from models.event import Event, VALID_STATUS_CHOICES, EventStatus
from models.user import UserRole
from datetime import datetime
from extensions import cal
from models.user import User

events_bp = Blueprint("events", __name__, url_prefix="/events")

@events_bp.route("/event_cancel", methods=["POST"])
def event_cancel():
    event_id = request.form.get("event_id")

    #statement = db.select(Event).where(Event.id == event_id)
    statement = (
        db.select(Event, User.first_name)
        .outerjoin(User, Event.user_id == User.id).where(Event.id == event_id)
    )
    result = db.session.execute(statement).first()
    event, first_name = result

    event.status = EventStatus.PENDING_CANCELED
    db.session.commit()

    subject = "Event Cancellation Request"
    greeting = f'Good day {first_name},'

    status = 'Status: Cancellation Request. Your request has been sent to the administrator.'

    my_email.send_email(event, subject, greeting, status)

    return render_template("event_confirmation.html", event_data=event)


@events_bp.route("/event_add", methods=["GET", "POST"])
@login_required
@roles_required(UserRole.USER, UserRole.ADMIN)
def event_add():

    if request.method == "GET":

        # Let's create an empty dictionary to send to the html page
        event = {
            "id": "",
            "summary": "",
            "status": "",
            "user_id": "",
            "dtstart": "",
            "dtend": "",
            "cost": "",
            "contact_name": "",
            "contact_email": "",
            "contact_phone": ""

        }
        return render_template("event_add_modify.html", event=event, action="events.event_add")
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
        start_time = data.get("start_time")
        end_time = data.get("end_time")
        status = EventStatus.PENDING# is the status valid?
        user_id = current_user.id
        cost = data.get("cost")

        tz = ZoneInfo("America/New_York")
        start_dt = end_dt = None #quiet warnings
        if start_time is not None and end_time is not None and date is not None:
            start_dt = datetime.fromisoformat(f'{date}T{start_time}').replace(tzinfo=tz)
            end_dt = datetime.fromisoformat(f'{date}T{end_time}').replace(tzinfo=tz)
            new_event = Event(summary, status, user_id, date, start_dt, end_dt)
        new_event.contact_name = name
        new_event.contact_email = email
        new_event.contact_phone = phone
        new_event.cost = cost

        # as a test, upload to the calendar.  This will be done when status is changed
        if date is not None:
            dt = datetime.fromisoformat(date)

        # let's do some error checking
        error = False
        if not new_event.contact_email == "":
            error_email, string = my_email.validate_email(new_event.contact_email)
            if not error_email:
                flash(f"{new_event.contact_email} {string}")
                error = True
        if not end_dt >= start_dt:
            flash(f"end time {end_dt.strftime("%H:%M %p")} is earlier than start time {start_dt.strftime("%H:%M %p")}")
            error = True
        if error:
            return render_template("error.html")

        new_event.date = dt.strftime("%B %d, %Y")

        try:
            #new_event.url = url
            db.session.add(new_event)
            db.session.commit()


            status = 'This request has been sent to the administrator, you will receive confirmation of status change.'
            subject = "Booking request confirmation"
            message = 'Thank you for your booking request, you will find the details below.'
            my_email.send_email(new_event, subject, message, status)

            return render_template("event_confirmation.html", event_data=new_event, message=message)
        except SQLAlchemyError as e:
            db.session.rollback()
            return jsonify({"error": f"Could not save event: {e}"}), 500

@events_bp.route("/list", methods=["GET", "POST"])
@login_required
@roles_required(UserRole.USER, UserRole.ADMIN, UserRole.APPROVER)
def list_events():

    if request.is_json:
        data = request.get_json()
        user_id_list = data.get("user_id_list")
    else:
        data = request.form

    statement = db.select(Event)

    if user_id_list:
        statement = statement.where(Event.user_id.in_(user_id_list)).where(Event.status != "canceled")
        view = "All Events"
    else:
        view = "My Event List"
    statement = statement.order_by(Event.user_id)
    all_events = db.session.execute(statement).scalars().all()

    for event in all_events:
        print(event.name, event.user_id)

    return render_template("events.html", all_events=all_events, view=view)

@events_bp.route("/event_status_change_bulk", methods=["POST"])
@roles_required(UserRole.ADMIN, UserRole.APPROVER)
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
@roles_required(UserRole.GUEST, UserRole.ADMIN, UserRole.APPROVER)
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
@roles_required(UserRole.ADMIN, UserRole.APPROVER)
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


@events_bp.route("/events_list_mine", methods=["GET", "POST"])
@roles_required(UserRole.USER, UserRole.ADMIN, UserRole.APPROVER)
def events_list_mine():
    #by default, we will only show current user's events
    view = "My Event List"

    if request.method == 'GET':
        statement = (
            db.select(Event)
            .where(Event.user_id == current_user.id)
            .where(Event.status != "canceled" )
            .order_by(Event.id)
        )
    if request.method == 'POST':
        statement = (
            db.select(Event)
            .where(Event.status != "canceled" )
            .order_by(Event.id)
        )
        clicked_button = request.form.get('action')
        if clicked_button == 'show_mine':
            statement = statement.where(Event.user_id == current_user.id)
        else:
            view = "All Event List"

    all_events = db.session.execute(statement).scalars().all()
    print(type(all_events), flush=True)
    return render_template("events.html", all_events=all_events, user_id=current_user.id, view=view)

@events_bp.route("/event_modify", methods=["GET", "POST"])
@roles_required(UserRole.USER, UserRole.ADMIN, UserRole.APPROVER)
def event_modify():
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    user_id = current_user.id
    print(f"{request=}", flush=True)

    if request.method == "GET":
        event_id = request.args.get('event_id')
        print(f"{event_id=}", flush=True)
        statement = db.select(Event).where(Event.id == event_id)
        event = db.session.execute(statement).scalars().first()
        print(f"{event.dtstart=}", flush=True)
        return render_template("event_add_modify.html", event=event, method="Modify", action="events.event_modify")

    if request.method == "POST":
        event_id = request.form.get("event_id")

        # get the event and make updates
        statement = db.select(Event).where(Event.id == event_id)
        event = db.session.execute(statement).scalars().first()

        # grab the form data
        summary = request.form.get("event_summary")
        contact_name = request.form.get("name")
        contact_email = request.form.get("email")
        contact_phone = request.form.get("phone")
        cost = request.form.get("cost")
        date = data.get("date")
        start_time = data.get("start_time")
        end_time = data.get("end_time")
        start_dt = datetime.fromisoformat(f'{date}T{start_time}')
        end_dt = datetime.fromisoformat(f'{date}T{end_time}')

        changed = False
        cal_event_changed = False
        approver_required = False  # only a change in date or time requires admin approval

        # let's see if anything changed
        if event.summary != summary and summary != "":
            event.summary = summary
            changed = True
            cal_event_changed = True
        if event.contact_name != contact_name and contact_name != "":
            event.contact_name = contact_name
            changed = True
        if event.contact_email != contact_email and contact_email != "":
            event.contact_email = contact_email
            changed = True
        if event.contact_phone != contact_phone and contact_phone!= "":
            event.contact_phone = contact_phone
            changed = True
        if event.cost != cost and cost != "":
            event.cost = cost
            changed = True

        if cal_event_changed:
            # update on calendar, only the summary is on the calendar
            cal_event = cal.get_event(event.url)
            with cal_event.edit_icalendar_component() as comp:
                comp["SUMMARY"] = summary

        # now let's see if the datetime changed.  This is treated a bit differently
        if start_dt != "":
            if event.dtstart != start_dt:
                event.previous_dtstart = event.dtstart
                event.dtstart = start_dt
                changed = True
                event.status = "modified"
                approver_required = True

        if end_dt != "":
            if event.dtend != end_dt:
                event.previous_dtend = event.dtend
                event.dtend = end_dt
                changed = True
                event.status = "modified"
                approver_required = True

        if changed:
            db.session.commit()
            return render_template("event_confirmation.html", event_data=event)


    #if request.method == "POST" and event is not None:
    #    event.name = name
    #    db.session.commit()
    #    return jsonify({"message": "Event updated", "name": event.name})

        return jsonify(f'{event_id=}')


