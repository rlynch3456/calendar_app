from models.event import Event
from extensions import db
import secrets

def generate_secret():

    secret =  secrets.token_urlsafe(32)
    print(f"Secret generated: ", {str(secret)})
    return secret

def reset_database():
    db.drop_all()    # Wipes all tables, columns, and rows completely

def load_sample_data():
    """Load sample data into the database."""

    print(f"Loading sample records...")
    new_event = Event(summary="Sample Event Name", user_id = 1, status="pending")

    try:
        db.session.add(new_event)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Failed to load sample event: {str(e)}")
    # Example:
    # for i in range(count):
    #     user = User(username=f"testuser{i}")
    #     db.session.add(user)

    # db.session.commit()

    print("Sample data loaded.")