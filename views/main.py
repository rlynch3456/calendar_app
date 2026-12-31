# main.py or inside a blueprints folder
from flask import Blueprint, redirect, url_for, flash
import tokens
from models.user import UserRole
from login_helpers import roles_required
from flask import request, render_template


main_bp = Blueprint('main', __name__)

@main_bp.route("/")
def home():
    return redirect(url_for('calendar.calendar_view'))

@main_bp.route("/generate_token", methods=["POST", "GET"])
@roles_required(UserRole.ADMIN)
def generate_token():

    if request.method == "GET":
        return render_template("email.html", message="New User")
    elif request.method == "POST":
        token = tokens.generate_registration_token()
        return token
    else:
        flash("Invalid`")
        return url_for("error.html")





