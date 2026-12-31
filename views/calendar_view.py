from calendar_package.my_calendar import SynologyCalendarClient
import dotenv
from flask import Blueprint, request, jsonify, render_template
from os import getenv
from datetime import datetime
from calendar import monthrange, HTMLCalendar, MONDAY, SUNDAY, month_name
from flask_login import login_required
import json
from extensions import cal
calendar_bp = Blueprint('calendar', __name__, url_prefix="/calendar")

class CustomHTMLCalendar(HTMLCalendar):
    def __init__(self,  bookings, events, highlight_color="#ffe0e0", firstweekday=MONDAY):
        super().__init__(firstweekday)
        self.bookings = bookings
        self.events = events or {}
        self.highlight_color = highlight_color

        print(f'len(events): {len(self.events)}', flush=True)
    def formatday(self, day, weekday):
        if day == 0:
            return '<td class="noday">&nbsp;</td>'
        classes = ["day-cell"]

        day_events = self.events[day]
        events_json = json.dumps(day_events)

        classes.append("has-event")
        # highlight days with events
        style = ""
        if len(day_events) > 0:
            classes.append("has-event")
            style = f' style="background-color:{self.highlight_color};"'

        return (
            f'<td class="day-cell" '
            f'data-day="{day}" '
            f"data-events='{events_json}'{style}>"
            f"<div class='day-number'>{day}</div>"
            f"</td>"
        )


@calendar_bp.route('/', methods=['GET', 'POST'])
@login_required
def calendar_view():

    dotenv.load_dotenv()
    env = getenv("FLASK_ENVIRONMENT")
    if env == "development":
        prefix = "debug_"
    else:
        prefix = ""

    now = datetime.now()
    ics_url = getenv(f'{prefix}ICS_URL', "")
    ics_user = getenv(f'{prefix}CALENDAR_USERNAME', "")
    ics_pass = getenv(f'{prefix}CALENDAR_PASSWORD',"")
    #try:
    #    calendar_client = SynologyCalendarClient(ics_url, ics_user, ics_pass)
    #except Exception as e:
    #    return jsonify({"error": str(e)}), 500

    year = now.year
    month = now.month

    if request.method == "POST":
        month = int(request.form["month"])
        year = int(request.form["year"])

    num_days = monthrange(year, month)[1]
    events = cal.find_events(
        start = datetime(year, month, 1, 0, 0),
        end = datetime(year, month, num_days, 23, 59)
    )
    print("From calendar view")

    for event in events:
        print("f{event=}", flush=True)
    print(f"len(events): {len(events)}", flush=True)
    length = 32
    bookings = [0]*(length+1)
    booking_strings = [[] for _ in range(length)]

    for event in range(len(events)):
        #day = event.timetuple().tm_mday
        day = events[event].icalendar_component.DTSTART.day
        text = events[event].icalendar_component.summary
        start_time = events[event].icalendar_component.DTSTART.strftime("%-I:%M %p")
        end_time = events[event].icalendar_component.DTEND.strftime("%-I:%M %p")
        booking_strings[day].append(f'{start_time} to {end_time} - {text}')
        bookings[day] = 1

    cal_html = CustomHTMLCalendar(
        bookings,
        events=booking_strings,
        firstweekday=SUNDAY,
    )

    calendar_html = cal_html.formatmonth(year, month)

    return render_template(
        "calendar.html",
        calendar_html=calendar_html,
        year=year,
        month=month,
        months=list(enumerate(month_name))[1:],
        years=range(now.year, now.year + 6)
    )