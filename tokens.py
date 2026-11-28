# tokens.py

import secrets
import hashlib


def generate_registration_token():

    # Generate the actual token
    token = secrets.token_urlsafe(32)

    # Generate the database representation
    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    return token, token_hash


def hash_registration_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()