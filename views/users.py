# views/events.py
import bcrypt
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session
from extensions import db
from models.event import Event
from flask_bcrypt import Bcrypt, check_password_hash, generate_password_hash
from models.user import User, UserRole, VALID_ROLES
from flask_login import login_user, current_user, logout_user
from login_helpers import roles_required

users_bp = Blueprint("users", __name__, url_prefix="/users")



@users_bp.route("/login", methods=["GET", "POST"])
def login():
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
    user = db.session.query(User).filter(User.username == username).first()

    # Check that the user exists
    if user is None:
        return jsonify({"error": "Invalid username or password"}), 401

    if not user.check_password(password):
        return jsonify({"error": "Incorrect password"}), 400

    # After your validation checks:
    result = login_user(user)

    return jsonify({"success": "logged in"}), 200



@users_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    return jsonify({"success": "logged out"}), 200

@users_bp.route("/create", methods=["GET", "POST"])
@roles_required(UserRole.ADMIN)
def create_user():
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    for key, value in data.items():
        if not value:
            return jsonify({"error": "Missing data"}), 400

    username = data.get("username")
    lname = data.get("lname")
    fname = data.get("fname")
    password = data.get("password")
    email = data.get("email")
    role = data.get("role")
    if not data.get("role") in VALID_ROLES:
        return jsonify({"error": "role must be one of {}".format(VALID_ROLES)}), 400

    #check to see if this user already exists
    user = db.session.query(User).filter(User.username == username).first()
    if user:
        return jsonify({"error": "User already exists"}), 400

    hashed_password = generate_password_hash(password).decode("utf-8")
    new_user = User(username=username, lname=lname, fname=fname, email=email,hashed_password=hashed_password, role=role)
    print(new_user.hashed_password, flush=True)
    #return data
    try:
        db.session.add(new_user)
        db.session.commit()
        return "New User created", 201
    except Exception as e:
        db.session.rollback()
        print(e, flush=True)
        return jsonify({"error": "Could not save event"}), 500
