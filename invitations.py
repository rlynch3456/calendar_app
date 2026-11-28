# invitations.py

from datetime import datetime, timedelta, UTC

from flask import url_for
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import RegistrationInvite
from tokens import generate_registration_token
from email_helper import EmailHelper

def create_registration_invite(
    email,
    role,
    created_by_id
):

    # Generate token and database hash
    token, token_hash = generate_registration_token()

    # Use UTC-naive timestamps consistently
    now = datetime.now(UTC)

    invite = RegistrationInvite(
        email=email.strip().lower(),
        token_hash=token_hash,
        role=role,
        created_by_id=created_by_id,
        created_at=now,
        expires_at=now + timedelta(hours=72)
    )
    try:
        db.session.add(invite)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    except Exception:
        # Re-raising satisfies most linters because the error is not silently swallowed
        db.rollback()
        raise

    # Create the registration URL
    registration_url = url_for(
        "users.register",
        token=token,
        _external=True
    )

    # Send email using your existing module
    send_registration_email(
        email,
        registration_url
    )

    return invite


def send_registration_email(email, registration_url):
    print("got to send_registration_email", flush=True)
    # Replace this function with your existing email module.
    # The function below is deliberately a placeholder.
    email_helper = EmailHelper()

    html = f"""
            <!DOCTYPE html>
        <html lang="en">
        <head>
          <meta charset="UTF-8">
          <meta name="viewport" content="width=device-width, initial-scale=1.0">
          <title>Complete Your Registration</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.5; color: #333333;">
          <h2>You have been invited to register</h2>
          <p>Please click the link below to complete your registration.</p>
          <p>
            <a href="{registration_url}" target="_blank">Complete Registration</a>
          </p>
          <p style="font-size: 14px; color: #666666;">
            This link expires in 72 hours and can only be used once.
          </p>
        </body>
        </html>

    """

    # Example:
    # your_email_module.send_email(
    #     to=email,
    #     subject="Application Registration",
    #     html=html
    # )

    email_helper.create_and_send_email("Calendar App Invitation", {"To": [email]}, html)

    #raise NotImplementedError(
    #    "Connect this function to your email module"
    #)