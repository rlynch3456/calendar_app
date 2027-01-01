from flask import redirect, url_for
from extensions import db, login_manager, bcrypt, csrf, cal
import os
from views.events import events_bp
from views.users import users_bp
from views.main import main_bp
from views.calendar_view import calendar_bp
from views.approver import approver_bp
from models.user import User
from datetime import timedelta
import argparse
from dotenv import load_dotenv
import utils

from flask import Flask

app = Flask(__name__)

# Assume db is your SQLAlchemy instance
# from your models import db, User, Event

bcrypt.init_app(app)

# 1. Define the blueprint
#vents_bp = Blueprint('events', __name__)
def create_app():
    #app = Flask(__name__)

    # Read the environment variable; default to development for safety
    basedir = os.path.abspath(os.path.dirname(__file__))
    load_dotenv(os.path.join(basedir, ".env"))
    environment = os.getenv("FLASK_ENVIRONMENT", "development").lower()

    if environment == "development":
        prefix = "debug_"
    elif environment == "production":
        prefix = ""
    else:
        raise ValueError(f"Invalid FLASK_ENVIRONMENT: {environment}")

    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'data', f'{prefix}app.db')

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    secret_key = os.getenv("FLASK_SECRET_KEY")
    app.config["SECRET_KEY"] = secret_key
    app.config["WTF_CSRF_TIME_LIMIT"] = None

    app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=180)
    app.config["REMEMBER_COOKIE_SECURE"] = True
    app.config["REMEMBER_COOKIE_HTTPONLY"] = True
    app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"

    # Bind the SQLAlchemy instance to this specific app context
    db.init_app(app)

    env = os.getenv("FLASK_ENVIRONMENT", "")
    if env == "development":
        prefix = "debug_"
    else:
        prefix = ""

    url = os.getenv(f"{prefix}ICS_URL", "")
    username = os.getenv(f"{prefix}CALENDAR_USERNAME", "")
    password = os.getenv(f"{prefix}CALENDAR_PASSWORD", "")

    try:
        cal.init_cal(url, username, password)
    except Exception as e:
        print(f'Exception: {e}')
    # Import models within the app context so db.create_all() can see them

    login_manager.init_app(app)

    with app.app_context():
        db.create_all()  # Safely creates 'users' and 'events' tables

    # Register blueprints/views here later
    # from views.auth import auth_bp
    # app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(approver_bp)

    @app.context_processor
    def inject_status_colors():
        return {
            'status_colors': {
                'pending': 'bg-warning text-dark',
                'approved': 'bg-success',
                'canceled': 'bg-danger',
                'complete': 'bg-primary',
                'confirmed': 'bg-success'
            }
        }

    #login_manager.login_view = "users.login"
    login_manager.login_view = "login"

    csrf.init_app(app)

    return app



@login_manager.unauthorized_handler
def unauthorized():
    print("Flask-Login: user is not authenticated")
    return redirect(url_for("users.login"))

@login_manager.user_loader
def load_user(user_id):
    user = db.session.get(User, int(user_id))
    return user

if __name__ == "__main__":


    app = create_app()

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--load-sample-data",
        action="store_true"
    )
    parser.add_argument(
        "--reset-database",
        action="store_true"
    )
    args = parser.parse_args()

    if args.reset_database:
        with app.app_context():
            utils.reset_database()
    if args.load_sample_data:
        with app.app_context():
            utils.load_sample_data()
    #print(app.url_map)
    app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=False)
