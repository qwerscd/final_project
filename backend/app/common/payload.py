import re
from datetime import time

from flask import request

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def json_body():
    value = request.get_json(silent=True)
    return value if isinstance(value, dict) else {}


def required_text(payload, key, label, maximum=255):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is required.")
    value = value.strip()
    if len(value) > maximum:
        raise ValueError(f"{label} must be {maximum} characters or fewer.")
    return value


def required_secret(payload, key, label, maximum=128):
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} is required.")
    if len(value) > maximum:
        raise ValueError(f"{label} must be {maximum} characters or fewer.")
    return value


def optional_text(payload, key, maximum=255):
    value = payload.get(key)
    if value is None:
        return None
    value = str(value).strip()
    if len(value) > maximum:
        raise ValueError(f"{key} must be {maximum} characters or fewer.")
    return value or None


def valid_email(value):
    return value is None or EMAIL_PATTERN.fullmatch(value) is not None


def normalize_time(value, label):
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a valid time.")
    try:
        parsed = time.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{label} must be a valid time.")
    if parsed.tzinfo is not None:
        raise ValueError(f"{label} must not include a timezone.")
    return parsed.strftime("%H:%M:%S")


def optional_id(value, label):
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a valid identifier.")
    try:
        identifier = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a valid identifier.")
    if identifier < 1:
        raise ValueError(f"{label} must be a valid identifier.")
    return identifier
