import base64
import hashlib
import hmac
import secrets


def hash_password(password):
    salt = secrets.token_urlsafe(18)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000)
    encoded = base64.b64encode(digest).decode()
    return f"pbkdf2$sha256$600000${salt}${encoded}"


def verify_password(password, stored_hash):
    try:
        _, algorithm, iterations, salt, expected = stored_hash.split("$", 4)
        if algorithm != "sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            algorithm,
            password.encode(),
            salt.encode(),
            int(iterations),
        )
        actual = base64.b64encode(digest).decode()
        return hmac.compare_digest(actual, expected)
    except (AttributeError, ValueError):
        return False


def valid_password(value):
    return isinstance(value, str) and 6 <= len(value) <= 128
