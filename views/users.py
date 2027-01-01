# views/users.py
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session, flash, current_app
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models.user import User, UserRole
from flask_login import login_user, current_user, logout_user, login_required
from login_helpers import roles_required
from tokens import hash_registration_token
import re
from datetime import datetime, UTC
from sqlalchemy import update
from models.invitation import RegistrationInvite
from invitations import create_registration_invite
from email_package import validate
import click

users_bp = Blueprint("users", __name__, url_prefix="/users")

@users_bp.cli.command("add-admin")
@click.option("--username", prompt="Username")
@click.option("--first_name", prompt="First Name")
@click.option("--last_name", prompt="Last Name")
@click.option("--email", prompt="Email address")
@click.password_option()
def add_user(username, password, first_name, last_name, email):
    if User.query.filter_by(username=username).first():
        click.echo("Username already exists")
        return

    admin = User()
    admin.username = username
    admin.first_name = first_name
    admin.last_name = last_name
    admin.email = email
    admin.role = UserRole.ADMIN
    admin.is_active = True
    admin.set_password(password)
    try:
        db.session.add(admin)
        db.session.commit()
        click.echo("Added user")
    except SQLAlchemyError as e:
        db.session.rollback()
        click.echo(f'SQLAlchemy error: {e}')

    return

@users_bp.route("/user_status")
def user_status():
    return current_user.role


@users_bp.route("/login", methods=["GET", "POST"])
def login():
    #print("LOGIN ROUTE REACHED:", request.method, flush=True)
    if request.method == "GET":
        return render_template("login.html")
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    for key, value in data.items():
        if not value:
            return jsonify({"error": "Missing data"}), 400

    username = data.get("username")
    password = data.get("password")
    remember = request.form.get("remember") == "on"

    user = db.session.query(User).filter(User.username == username).first()

    # Check that the user exists
    if user is None:
        return render_template("login.html", message="Username not found"), 401

    if not user.check_password(password):
        return render_template("login.html", message="Incorrect password"), 400

    # After your validation checks:
    login_user(user, remember=remember)
    return redirect(url_for("calendar.calendar_view"))

@users_bp.route("/csrf-test", methods=["GET", "POST"])
def csrf_test():

    if request.method == "GET":
        from flask_wtf.csrf import generate_csrf

        token = generate_csrf()

        print("GET SESSION:", dict(session), flush=True)
        print("GET TOKEN:", token, flush=True)

        return render_template("csrf_test.html", token=token)

    return "POST reached successfully"

@users_bp.route("/logout", methods=["get"])
def logout():
    logout_user()
    #return redirect(url_for("calendar.calendar_view")), 200
    return redirect(url_for("calendar.calendar_view"))

@users_bp.route(
    "/invite",
    methods=["GET", "POST"]
)
@login_required
@roles_required("admin")
def invite_user():
    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        is_valid = validate.validate_email(email)
        if not is_valid:
            # clear all previous flash messages before displaying this one
            session.pop("_flashes", None)
            flash(f"Email address '{email}' is not valid.", "danger")
            return render_template("error.html")

        role = request.form.get(
            "role", "user"
        ).strip().lower()
        print(email, role, flush=True)
        if not email:
            flash("Email address is required.", "danger")
            return redirect(url_for("users.invite_user"))

        # Never permit administrator invitations here
        if role not in ("user", "guest"):
            flash("Invalid user role.", "danger")
            return redirect(url_for("users.invite_user"))

        # Check if email already belongs to a user
        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:
            flash(
                "This email address is already registered.",
                "warning"
            )
            return redirect(url_for("users.invite_user"))

        try:

            create_registration_invite(
                email=email,
                role=role,
                created_by_id=current_user.id
            )

            flash(
                "Registration invitation sent.",
                "success"
            )

        except Exception as e:

            current_app.logger.exception(
                f"Unable to create registration invitation: {e}"
            )

            flash(
                f"Unable to send invitation: {e}",
                "danger"
            )

        return redirect(url_for("users.invite_user"))

    return render_template(
        "users/invite.html"
    )

@users_bp.route(
    "/register/<token>",
    methods=["GET", "POST"]
)
def register(token):

    token_hash = hash_registration_token(token)

    now = datetime.now(UTC)

    # Find invitation
    invite = RegistrationInvite.query.filter_by(
        token_hash=token_hash
    ).first()

    if not invite:
        flash("Invalid registration link.", "danger")
        return redirect(url_for("users.login"))

    # Check invitation status
    if invite.used_at is not None:
        flash(
            "This registration link has already been used.",
            "warning"
        )
        return redirect(url_for("users.login"))

    if invite.revoked_at is not None:
        flash(
            "This registration link has been revoked.",
            "danger"
        )
        return redirect(url_for("users.login"))

    if invite.expires_at <= now:
        flash(
            "This registration link has expired.",
            "warning"
        )
        return redirect(url_for("users.login"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()
        first_name = request.form.get(
            "inputFirstName", "")
        last_name = request.form.get(
            "inputLastName", "")
        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        # Basic validation
        if not username or not password:
            flash(
                "Username and password are required.",
                "danger"
            )

            return render_template(
                "users/register.html"
            )

        if len(username) < 3 or len(username) > 50:
            flash(
                "Username must be between 3 and 50 characters.",
                "danger"
            )

            return render_template(
                "users/register.html"
            )

        if not re.fullmatch(
            r"[A-Za-z0-9_.-]+",
            username
        ):
            flash(
                "Username contains invalid characters.",
                "danger"
            )

            return render_template(
                "users/register.html"
            )

        if len(password) < 12:
            flash(
                "Password must be at least 12 characters.",
                "danger"
            )

            return render_template(
                "users/register.html"
            )

        if password != confirm_password:
            flash(
                "Passwords do not match.",
                "danger"
            )

            return render_template(
                "users/register.html"
            )

        # Check username uniqueness
        existing_user = User.query.filter_by(
            username=username
        ).first()

        if existing_user:
            flash(
                "Username is already taken.",
                "danger"
            )

            return render_template(
                "users/register.html"
            )

        # Re-read the invitation and consume it atomically.
        # Only one request can successfully update used_at.
        claim = db.session.execute(
            update(RegistrationInvite)
            .where(
                RegistrationInvite.id == invite.id,
                RegistrationInvite.used_at.is_(None),
                RegistrationInvite.revoked_at.is_(None),
                RegistrationInvite.expires_at > now
            )
            .values(used_at=now)
        )

        if claim.rowcount != 1:
            db.session.rollback()

            flash(
                "This invitation is no longer valid.",
                "danger"
            )

            return redirect(url_for("users.login"))

        # Create the user
        user = User(

        )
        user.username = username,
        user.email = invite.email,
        user.role = invite.role,
        user.first_name = first_name,
        user.last_name = last_name
        user.set_password(password)
        db.session.add(user)

        try:

            # Commit invitation redemption and user creation
            # together in one transaction.
            db.session.commit()

        except SQLAlchemyError as e:

            db.session.rollback()

            current_app.logger.exception(
                f"Registration failed: {e}"
            )

            flash(
                f"Unable to complete registration: {e}",
                "danger"
            )

            return redirect(
                url_for("users.register", token=token)
            )

        flash(
            "Registration successful. You may now log in.",
            "success"
        )

        return redirect(url_for("users.login"))

    return render_template(
        "users/register.html"
    )