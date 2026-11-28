from pathlib import Path
from uuid import uuid4

from flask import Blueprint, current_app, g, request, send_from_directory

from app.common.auth import require_auth
from app.common.db import get_db, query_one
from app.common.payload import (
    json_body,
    optional_text,
    required_secret,
    required_text,
    valid_email,
)
from app.common.response import failure, success
from app.common.security import hash_password, valid_password, verify_password

profile_bp = Blueprint("profile", __name__)


def _detect_avatar_format(content):
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if len(content) >= 10 and content.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if (
        len(content) >= 12
        and content.startswith(b"RIFF")
        and content[8:12] == b"WEBP"
    ):
        return ".webp"
    if len(content) >= 14 and content.startswith(b"BM"):
        return ".bmp"
    raise ValueError("Choose a JPG, PNG, GIF, WebP, or BMP image.")


@profile_bp.get("")
@require_auth()
def get_profile():
    user = query_one(
        """
        SELECT u.id, u.username, u.nickname, u.email, u.phone, u.status,
               u.avatar_filename,
               r.code AS role_code, r.name AS role_name,
               sp.student_no, sp.major, sp.grade_level, d1.name AS student_department,
               tp.teacher_no, tp.title, d2.name AS teacher_department,
               ap.staff_no
        FROM sys_user u
        JOIN sys_role r ON r.id = u.role_id
        LEFT JOIN student_profile sp ON sp.user_id = u.id
        LEFT JOIN department d1 ON d1.id = sp.department_id
        LEFT JOIN teacher_profile tp ON tp.user_id = u.id
        LEFT JOIN department d2 ON d2.id = tp.department_id
        LEFT JOIN admin_profile ap ON ap.user_id = u.id
        WHERE u.id = %s
        """,
        (g.current_user["id"],),
    )
    user["has_avatar"] = bool(user.pop("avatar_filename", None))
    return success(user)


@profile_bp.patch("")
@require_auth()
def update_profile():
    payload = json_body()
    nickname = required_text(payload, "nickname", "Name", 120)
    email = optional_text(payload, "email", 160)
    phone = optional_text(payload, "phone", 32)
    if not valid_email(email):
        return failure("Enter a valid email address.", 400)
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE sys_user SET nickname = %s, email = %s, phone = %s WHERE id = %s",
            (nickname, email, phone, g.current_user["id"]),
        )
        if g.current_user["role_code"] == "student":
            cursor.execute(
                "UPDATE student_profile SET major = %s, grade_level = %s WHERE user_id = %s",
                (
                    optional_text(payload, "major", 120),
                    optional_text(payload, "gradeLevel", 32),
                    g.current_user["id"],
                ),
            )
        elif g.current_user["role_code"] == "teacher":
            cursor.execute(
                "UPDATE teacher_profile SET title = %s WHERE user_id = %s",
                (optional_text(payload, "title", 80), g.current_user["id"]),
            )
    connection.commit()
    return get_profile()


@profile_bp.get("/avatar")
@require_auth()
def get_avatar():
    user = query_one(
        "SELECT avatar_filename FROM sys_user WHERE id = %s",
        (g.current_user["id"],),
    )
    if not user or not user["avatar_filename"]:
        return failure("No profile photo has been uploaded.", 404)

    response = send_from_directory(
        current_app.config["AVATAR_UPLOAD_FOLDER"],
        user["avatar_filename"],
        conditional=True,
        max_age=0,
    )
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@profile_bp.post("/avatar")
@require_auth()
def upload_avatar():
    uploaded_file = request.files.get("avatar")
    if uploaded_file is None:
        return failure("Choose an image file.", 400)

    maximum_size = current_app.config["AVATAR_MAX_FILE_SIZE"]
    content = uploaded_file.stream.read(maximum_size + 1)
    if len(content) > maximum_size:
        return failure("Uploaded file must be 5 MB or smaller.", 413)
    if not content:
        return failure("The selected image is empty.", 400)

    extension = _detect_avatar_format(content)
    filename = f"{uuid4().hex}{extension}"
    upload_folder = Path(current_app.config["AVATAR_UPLOAD_FOLDER"])
    avatar_path = upload_folder / filename

    try:
        with get_db().cursor() as cursor:
            cursor.execute(
                "SELECT avatar_filename FROM sys_user WHERE id = %s FOR UPDATE",
                (g.current_user["id"],),
            )
            previous_avatar = cursor.fetchone()["avatar_filename"]
            with avatar_path.open("xb") as avatar_file:
                avatar_file.write(content)
            cursor.execute(
                "UPDATE sys_user SET avatar_filename = %s WHERE id = %s",
                (filename, g.current_user["id"]),
            )
        get_db().commit()
    except Exception:
        avatar_path.unlink(missing_ok=True)
        raise

    if previous_avatar and Path(previous_avatar).name == previous_avatar:
        previous_path = upload_folder / previous_avatar
        try:
            previous_path.unlink(missing_ok=True)
        except OSError:
            current_app.logger.warning("Could not remove the previous avatar file.")

    return get_profile()


@profile_bp.put("/password")
@require_auth()
def change_password():
    payload = json_body()
    current_password = required_secret(payload, "currentPassword", "Current password")
    new_password = required_secret(payload, "newPassword", "New password")
    if not valid_password(new_password):
        return failure("Password must contain between 6 and 128 characters.", 400)

    user = query_one("SELECT password_hash FROM sys_user WHERE id = %s", (g.current_user["id"],))
    if not verify_password(current_password, user["password_hash"]):
        return failure("Current password is incorrect.", 400)

    with get_db().cursor() as cursor:
        cursor.execute(
            "UPDATE sys_user SET password_hash = %s WHERE id = %s",
            (hash_password(new_password), g.current_user["id"]),
        )
        cursor.execute(
            "UPDATE auth_session SET revoked = 1 WHERE user_id = %s AND token_id <> %s",
            (g.current_user["id"], g.token_id),
        )
    get_db().commit()
    return success(None, "Password updated.")
