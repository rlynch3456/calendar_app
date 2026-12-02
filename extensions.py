# extensions.py

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect
from calendar_package.my_calendar import SynologyCalendarClient
from email_helper import EmailHelper

my_email = EmailHelper()
cal = SynologyCalendarClient()
db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()
csrf = CSRFProtect()

