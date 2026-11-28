import secrets

from flask import Blueprint, g

from app.common.auth import create_access_token, require_auth
from app.common.db import get_db, query_one
from app.common.payload import json_body, optional_text, required_secret, required_text, valid_email
from app.common.response import failure, success
from app.common.security import hash_password, valid_password, verify_password

auth_bp = Blueprint("auth", __name__)


def user_view(user):
    return {
        "id": user["id"],
        "username": user["username"],
        "nickname": user["nickname"],
        "email": user["email"],
        "phone": user["phone"],
        "role_code": user["role_code"],
        "role_name": user["role_name"],
        "has_avatar": bool(user.get("avatar_filename")),
    }


@auth_bp.post("/register")
def register_student():
    payload = json_body()
    username = required_text(payload, "username", "Username", 64)
    nickname = required_text(payload, "nickname", "Name", 120)
    password = required_secret(payload, "password", "Password")
    email = optional_text(payload, "email", 160)
    if not valid_password(password):
        return failure("Password must contain between 6 and 128 characters.", 400)
    if not valid_email(email):
        return failure("Enter a valid email address.", 400)
    if query_one("SELECT id FROM sys_user WHERE username = %s", (username,)):
        return failure("Username is already in use.", 409)

    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM sys_role WHERE code = 'student'")
        role = cursor.fetchone()
        if role is None:
            return failure("Student role is not configured.", 500)
        cursor.execute(
            """
            INSERT INTO sys_user (role_id, username, password_hash, nickname, email)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (role["id"], username, hash_password(password), nickname, email),
        )
        user_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO student_profile (user_id, student_no) VALUES (%s, %s)",
            (user_id, f"STU-{secrets.token_hex(4).upper()}"),
        )
    connection.commit()
    return success({"id": user_id}, "Account created. You can now sign in.")


@auth_bp.post("/login")
def login():
    payload = json_body()
    username = required_text(payload, "username", "Username", 64)
    password = required_secret(payload, "password", "Password")
    user = query_one(
        """
        SELECT u.id, u.username, u.password_hash, u.nickname, u.email, u.phone,
               u.avatar_filename,
               u.status, r.code AS role_code, r.name AS role_name
        FROM sys_user u
        JOIN sys_role r ON r.id = u.role_id
        WHERE u.username = %s
        """,
        (username,),
    )
    if not user or not verify_password(password, user["password_hash"]):
        return failure("Username or password is incorrect.", 401)
    if user["status"] != "active":
        return failure("This account is disabled.", 403)

    token = create_access_token(user["id"], user["role_code"])
    with get_db().cursor() as cursor:
        cursor.execute("UPDATE sys_user SET last_login_at = UTC_TIMESTAMP() WHERE id = %s", (user["id"],))
    get_db().commit()
    return success({"token": token, "user": user_view(user)})


@auth_bp.post("/logout")
@require_auth()
def logout():
    with get_db().cursor() as cursor:
        cursor.execute(
            "UPDATE auth_session SET revoked = 1 WHERE token_id = %s",
            (g.token_id,),
        )
    get_db().commit()
    return success(None, "Signed out.")


@auth_bp.get("/me")
@require_auth()
def current_session():
    return success(user_view(g.current_user))
