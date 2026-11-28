from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def roles_required(*allowed_roles):

    def decorator(view_function):
        @wraps(view_function)
        @login_required
        def wrapped_view(*args, **kwargs):
            print("Entered roles_required decorator")
            print(f"Authenticated: {current_user.is_authenticated}")
            print(f"Allowed roles: {allowed_roles}")

            if current_user.role not in allowed_roles:
                abort(403)

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator