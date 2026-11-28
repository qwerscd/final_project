from datetime import datetime, timezone
from functools import wraps
from uuid import uuid4

import jwt
from flask import current_app, g, request

from app.common.db import get_db, query_one
from app.common.response import failure


def create_access_token(user_id, role_code):
    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + current_app.config["TOKEN_LIFETIME"]
    token_id = str(uuid4())
    token = jwt.encode(
        {
            "sub": str(user_id),
            "role": role_code,
            "jti": token_id,
            "iat": issued_at,
            "exp": expires_at,
        },
        current_app.config["SECRET_KEY"],
        algorithm="HS256",
    )
    with get_db().cursor() as cursor:
        cursor.execute(
            "INSERT INTO auth_session (user_id, token_id, expires_at) VALUES (%s, %s, %s)",
            (user_id, token_id, expires_at.replace(tzinfo=None)),
        )
    get_db().commit()
    return token


def require_auth(*roles):
    def decorator(handler):
        @wraps(handler)
        def wrapped(*args, **kwargs):
            authorization = request.headers.get("Authorization", "")
            if not authorization.startswith("Bearer "):
                return failure("Authentication is required.", 401)

            token = authorization.removeprefix("Bearer ").strip()
            try:
                claims = jwt.decode(
                    token,
                    current_app.config["SECRET_KEY"],
                    algorithms=["HS256"],
                    options={"require": ["sub", "jti", "exp"]},
                )
            except jwt.PyJWTError:
                return failure("Your session has expired. Please sign in again.", 401)

            try:
                user_id = int(claims["sub"])
            except (TypeError, ValueError):
                return failure("Your session is invalid. Please sign in again.", 401)

            user = query_one(
                """
                SELECT u.id, u.username, u.email, u.phone, u.nickname, u.status,
                       u.avatar_filename,
                       r.code AS role_code, r.name AS role_name
                FROM sys_user u
                JOIN sys_role r ON r.id = u.role_id
                JOIN auth_session s ON s.user_id = u.id
                WHERE u.id = %s AND s.token_id = %s AND s.revoked = 0
                  AND s.expires_at > UTC_TIMESTAMP()
                """,
                (user_id, claims["jti"]),
            )
            if not user or user["status"] != "active":
                return failure("Your account is unavailable. Please sign in again.", 401)
            if roles and user["role_code"] not in roles:
                return failure("You do not have permission to perform this action.", 403)

            g.current_user = user
            g.token_id = claims["jti"]
            return handler(*args, **kwargs)

        return wrapped

    return decorator
