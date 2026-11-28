import json
import secrets
from decimal import Decimal, InvalidOperation

from flask import Blueprint, g, request

from app.common.auth import require_auth
from app.common.course_access import replace_course_schedule
from app.common.db import get_db, paginate, query_all, query_one
from app.common.payload import json_body, normalize_time, optional_id, optional_text, required_text, valid_email
from app.common.response import failure, page_result, success
from app.common.security import hash_password, valid_password

admin_bp = Blueprint("admin", __name__)


def _write_log(cursor, action, entity_type, entity_id=None, details=None):
    cursor.execute(
        """
        INSERT INTO operation_log (actor_id, action, entity_type, entity_id, details)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            g.current_user["id"],
            action,
            entity_type,
            entity_id,
            json.dumps(details) if details is not None else None,
        ),
    )


def _new_user_profile(cursor, user_id, role_code, payload):
    if role_code == "student":
        cursor.execute(
            """
            INSERT INTO student_profile (user_id, student_no, department_id, major, grade_level)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user_id,
                optional_text(payload, "studentNo", 40) or f"STU-{secrets.token_hex(4).upper()}",
                optional_id(payload.get("departmentId"), "Department"),
                optional_text(payload, "major", 120),
                optional_text(payload, "gradeLevel", 32),
            ),
        )
    elif role_code == "teacher":
        cursor.execute(
            """
            INSERT INTO teacher_profile (user_id, teacher_no, department_id, title)
            VALUES (%s, %s, %s, %s)
            """,
            (
                user_id,
                optional_text(payload, "teacherNo", 40) or f"TCH-{secrets.token_hex(4).upper()}",
                optional_id(payload.get("departmentId"), "Department"),
                optional_text(payload, "title", 80),
            ),
        )
    else:
        cursor.execute(
            "INSERT INTO admin_profile (user_id, staff_no) VALUES (%s, %s)",
            (user_id, optional_text(payload, "staffNo", 40) or f"ADM-{secrets.token_hex(4).upper()}"),
        )


def _course_values(payload):
    code = required_text(payload, "code", "Course code", 40).upper()
    title = required_text(payload, "title", "Course title", 180)
    term = required_text(payload, "term", "Term", 40)
    description = optional_text(payload, "description", 4000)
    category_id = optional_id(payload.get("categoryId"), "Category")
    teacher_id = optional_id(payload.get("teacherId"), "Teacher")
    try:
        credits = Decimal(str(payload.get("credits", 1)))
        capacity = int(payload.get("capacity", 40))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Credits and capacity must be valid numbers.")
    status = payload.get("status", "active")
    if not credits.is_finite() or credits <= 0 or credits > 99:
        raise ValueError("Credits must be between 0 and 99.")
    if capacity < 1 or capacity > 10000:
        raise ValueError("Capacity must be between 1 and 10000.")
    if status not in ("active", "inactive"):
        raise ValueError("Course status is invalid.")
    if category_id and not query_one("SELECT id FROM course_category WHERE id = %s", (category_id,)):
        raise ValueError("Course category was not found.")
    if teacher_id:
        teacher = query_one(
            """
            SELECT u.id FROM sys_user u JOIN sys_role r ON r.id = u.role_id
            WHERE u.id = %s AND r.code = 'teacher' AND u.status = 'active'
            """,
            (teacher_id,),
        )
        if not teacher:
            raise ValueError("An active teacher must be selected.")
    schedule = payload.get("schedule", [])
    if not isinstance(schedule, list):
        raise ValueError("Schedule must be a list.")
    for item in schedule:
        if not isinstance(item, dict):
            raise ValueError("Each schedule item must be an object.")
        try:
            weekday = int(item.get("weekday", 0))
        except (TypeError, ValueError):
            raise ValueError("Schedule weekday must be between 1 and 7.")
        if weekday < 1 or weekday > 7:
            raise ValueError("Schedule weekday must be between 1 and 7.")
        item["startTime"] = normalize_time(item.get("startTime"), "Schedule start time")
        item["endTime"] = normalize_time(item.get("endTime"), "Schedule end time")
        if item["endTime"] <= item["startTime"]:
            raise ValueError("Schedule end time must be after start time.")
    return code, title, description, category_id, teacher_id, credits, capacity, term, status, schedule


@admin_bp.get("/dashboard")
@require_auth("admin")
def dashboard():
    counts = query_one(
        """
        SELECT
            (
                SELECT COUNT(*)
                FROM sys_user u
                JOIN sys_role r ON r.id = u.role_id
                WHERE r.code = 'student' AND u.status = 'active'
            ) AS student_count,
            (
                SELECT COUNT(*)
                FROM sys_user u
                JOIN sys_role r ON r.id = u.role_id
                WHERE r.code = 'teacher' AND u.status = 'active'
            ) AS teacher_count,
            (SELECT COUNT(*) FROM course) AS course_count,
            (SELECT COUNT(*) FROM enrollment WHERE status = 'enrolled') AS enrollment_count
        """
    )
    enrollment_status = query_all(
        """
        SELECT status,
               CASE status WHEN 'enrolled' THEN 'Enrolled' ELSE 'Dropped' END AS status_name,
               COUNT(*) AS total
        FROM enrollment
        GROUP BY status
        ORDER BY CASE status WHEN 'enrolled' THEN 1 ELSE 2 END
        """
    )
    course_enrollment = query_all(
        """
        SELECT c.id, c.code, c.title,
               COUNT(e.id) AS enrollment_count
        FROM course c
        LEFT JOIN enrollment e ON e.course_id = c.id AND e.status = 'enrolled'
        GROUP BY c.id, c.code, c.title
        ORDER BY enrollment_count DESC, c.code
        LIMIT 6
        """
    )
    recent_enrollments = query_all(
        """
        SELECT e.id, e.enrolled_at, s.nickname AS student_name,
               c.code AS course_code, c.title AS course_title,
               CASE e.status WHEN 'enrolled' THEN 'Enrolled' ELSE 'Dropped' END AS status_name
        FROM enrollment e
        JOIN sys_user s ON s.id = e.student_id
        JOIN course c ON c.id = e.course_id
        ORDER BY e.enrolled_at DESC
        LIMIT 8
        """
    )
    return success({
        "counts": counts,
        "enrollmentStatus": enrollment_status,
        "courseEnrollment": course_enrollment,
        "recentEnrollments": recent_enrollments,
    })


@admin_bp.get("/users")
@require_auth("admin")
def list_users():
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    role_code = request.args.get("role", "").strip()
    status = request.args.get("status", "").strip()
    conditions = ["1 = 1"]
    params = []
    if keyword:
        pattern = f"%{keyword}%"
        conditions.append(
            "(u.username LIKE %s OR u.nickname LIKE %s OR u.email LIKE %s "
            "OR sp.student_no LIKE %s OR tp.teacher_no LIKE %s)"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern])
    if role_code in ("admin", "teacher", "student"):
        conditions.append("r.code = %s")
        params.append(role_code)
    if status in ("active", "disabled"):
        conditions.append("u.status = %s")
        params.append(status)
    where_clause = " AND ".join(conditions)
    joins = """
        FROM sys_user u
        JOIN sys_role r ON r.id = u.role_id
        LEFT JOIN student_profile sp ON sp.user_id = u.id
        LEFT JOIN teacher_profile tp ON tp.user_id = u.id
    """
    total = query_one(
        f"SELECT COUNT(*) AS total {joins} WHERE {where_clause}",
        tuple(params),
    )["total"]
    records = query_all(
        f"""
        SELECT u.id, u.username, u.nickname, u.email, u.phone, u.status,
               CASE u.status WHEN 'active' THEN 'Active' ELSE 'Disabled' END AS status_name,
               r.code AS role_code, r.name AS role_name,
               sp.student_no, sp.department_id AS student_department_id,
               sp.major, sp.grade_level,
               tp.teacher_no, tp.department_id AS teacher_department_id,
               tp.title, u.created_at
        {joins}
        WHERE {where_clause}
        ORDER BY r.id, u.username
        LIMIT %s OFFSET %s
        """,
        tuple([*params, size, offset]),
    )
    return success(page_result(records, total, page, size))


@admin_bp.get("/users/options")
@require_auth("admin")
def user_options():
    roles = query_all("SELECT code, name FROM sys_role ORDER BY id")
    departments = query_all("SELECT id, code, name FROM department ORDER BY name")
    teachers = query_all(
        """
        SELECT u.id, u.nickname, tp.teacher_no
        FROM sys_user u
        JOIN sys_role r ON r.id = u.role_id
        LEFT JOIN teacher_profile tp ON tp.user_id = u.id
        WHERE r.code = 'teacher' AND u.status = 'active'
        ORDER BY u.nickname
        """
    )
    return success({"roles": roles, "departments": departments, "teachers": teachers})


@admin_bp.post("/users")
@require_auth("admin")
def create_user():
    payload = json_body()
    username = required_text(payload, "username", "Username", 64)
    nickname = required_text(payload, "nickname", "Name", 120)
    role_code = payload.get("role")
    if role_code not in ("admin", "teacher", "student"):
        return failure("Select a valid role.", 400)
    password = payload.get("password") or "123456"
    if not valid_password(password):
        return failure("Password must contain between 6 and 128 characters.", 400)
    email = optional_text(payload, "email", 160)
    phone = optional_text(payload, "phone", 32)
    if not valid_email(email):
        return failure("Enter a valid email address.", 400)
    if query_one("SELECT id FROM sys_user WHERE username = %s", (username,)):
        return failure("Username is already in use.", 409)
    if email and query_one("SELECT id FROM sys_user WHERE email = %s", (email,)):
        return failure("Email is already in use.", 409)
    role = query_one("SELECT id FROM sys_role WHERE code = %s", (role_code,))
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO sys_user (role_id, username, password_hash, nickname, email, phone)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (role["id"], username, hash_password(password), nickname, email, phone),
        )
        user_id = cursor.lastrowid
        _new_user_profile(cursor, user_id, role_code, payload)
        _write_log(cursor, "create", "user", user_id, {"role": role_code})
    connection.commit()
    return success({"id": user_id}, "User created.")


@admin_bp.patch("/users/<int:user_id>")
@require_auth("admin")
def update_user(user_id):
    user = query_one(
        "SELECT u.id, r.code AS role_code FROM sys_user u JOIN sys_role r ON r.id = u.role_id WHERE u.id = %s",
        (user_id,),
    )
    if not user:
        return failure("User was not found.", 404)
    payload = json_body()
    nickname = required_text(payload, "nickname", "Name", 120)
    email = optional_text(payload, "email", 160)
    phone = optional_text(payload, "phone", 32)
    if not valid_email(email):
        return failure("Enter a valid email address.", 400)
    if email and query_one("SELECT id FROM sys_user WHERE email = %s AND id <> %s", (email, user_id)):
        return failure("Email is already in use.", 409)
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE sys_user SET nickname = %s, email = %s, phone = %s WHERE id = %s",
            (nickname, email, phone, user_id),
        )
        if user["role_code"] == "student":
            student_no = required_text(payload, "studentNo", "Student number", 40)
            cursor.execute(
                """
                UPDATE student_profile
                SET student_no = %s, major = %s, grade_level = %s, department_id = %s
                WHERE user_id = %s
                """,
                (
                    student_no,
                    optional_text(payload, "major", 120),
                    optional_text(payload, "gradeLevel", 32),
                    optional_id(payload.get("departmentId"), "Department"),
                    user_id,
                ),
            )
        elif user["role_code"] == "teacher":
            teacher_no = required_text(payload, "teacherNo", "Teacher number", 40)
            cursor.execute(
                """
                UPDATE teacher_profile
                SET teacher_no = %s, title = %s, department_id = %s
                WHERE user_id = %s
                """,
                (
                    teacher_no,
                    optional_text(payload, "title", 80),
                    optional_id(payload.get("departmentId"), "Department"),
                    user_id,
                ),
            )
        _write_log(cursor, "update", "user", user_id)
    connection.commit()
    return success(None, "User updated.")


@admin_bp.patch("/users/<int:user_id>/status")
@require_auth("admin")
def update_user_status(user_id):
    if user_id == g.current_user["id"]:
        return failure("You cannot disable your own account.", 400)
    payload = json_body()
    status = payload.get("status")
    if status not in ("active", "disabled"):
        return failure("Select a valid account status.", 400)
    if not query_one("SELECT id FROM sys_user WHERE id = %s", (user_id,)):
        return failure("User was not found.", 404)
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute("UPDATE sys_user SET status = %s WHERE id = %s", (status, user_id))
        if status == "disabled":
            cursor.execute("UPDATE auth_session SET revoked = 1 WHERE user_id = %s", (user_id,))
        _write_log(cursor, status, "user", user_id)
    connection.commit()
    return success(None, "Account status updated.")


@admin_bp.post("/users/<int:user_id>/reset-password")
@require_auth("admin")
def reset_password(user_id):
    if user_id == g.current_user["id"]:
        return failure("Use My Profile to change your own password.", 400)
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE sys_user SET password_hash = %s WHERE id = %s",
            (hash_password("123456"), user_id),
        )
        if cursor.rowcount == 0:
            connection.rollback()
            return failure("User was not found.", 404)
        cursor.execute("UPDATE auth_session SET revoked = 1 WHERE user_id = %s", (user_id,))
        _write_log(cursor, "reset-password", "user", user_id)
    connection.commit()
    return success(None, "Password reset to 123456.")


@admin_bp.get("/courses")
@require_auth("admin")
def list_courses():
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    term = request.args.get("term", "").strip()
    status = request.args.get("status", "").strip()
    teacher_id = request.args.get("teacherId", type=int)
    conditions = ["1 = 1"]
    params = []
    if keyword:
        pattern = f"%{keyword}%"
        conditions.append("(c.code LIKE %s OR c.title LIKE %s OR u.nickname LIKE %s)")
        params.extend([pattern, pattern, pattern])
    if term:
        conditions.append("c.term = %s")
        params.append(term)
    if status in ("active", "inactive"):
        conditions.append("c.status = %s")
        params.append(status)
    if teacher_id:
        conditions.append("c.teacher_id = %s")
        params.append(teacher_id)
    where_clause = " AND ".join(conditions)
    joins = """
        FROM course c
        LEFT JOIN sys_user u ON u.id = c.teacher_id
        LEFT JOIN course_category cc ON cc.id = c.category_id
        LEFT JOIN enrollment e ON e.course_id = c.id
    """
    total = query_one(
        f"SELECT COUNT(DISTINCT c.id) AS total {joins} WHERE {where_clause}",
        tuple(params),
    )["total"]
    records = query_all(
        f"""
        SELECT c.id, c.code, c.title, c.description, c.category_id,
               cc.name AS category_name, c.teacher_id, u.nickname AS teacher_name,
               c.credits, c.capacity, c.term, c.status,
               CASE c.status WHEN 'active' THEN 'Active' ELSE 'Inactive' END AS status_name,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.id END) AS enrolled_count
        {joins}
        WHERE {where_clause}
        GROUP BY c.id, cc.name, u.nickname
        ORDER BY c.term DESC, c.code
        LIMIT %s OFFSET %s
        """,
        tuple([*params, size, offset]),
    )
    return success(page_result(records, total, page, size))


@admin_bp.get("/courses/options")
@require_auth("admin")
def course_options():
    categories = query_all("SELECT id, name FROM course_category ORDER BY name")
    teachers = query_all(
        """
        SELECT u.id, u.nickname, tp.teacher_no
        FROM sys_user u JOIN sys_role r ON r.id = u.role_id
        LEFT JOIN teacher_profile tp ON tp.user_id = u.id
        WHERE r.code = 'teacher' AND u.status = 'active'
        ORDER BY u.nickname
        """
    )
    return success({"categories": categories, "teachers": teachers})


@admin_bp.post("/courses")
@require_auth("admin")
def create_course():
    values = _course_values(json_body())
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO course (code, title, description, category_id, teacher_id,
                                credits, capacity, term, status, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (*values[:9], g.current_user["id"]),
        )
        course_id = cursor.lastrowid
        replace_course_schedule(cursor, course_id, values[9])
        _write_log(cursor, "create", "course", course_id)
    connection.commit()
    return success({"id": course_id}, "Course created.")


@admin_bp.get("/courses/<int:course_id>")
@require_auth("admin")
def get_course(course_id):
    course = query_one(
        """
        SELECT id, code, title, description, category_id, teacher_id,
               credits, capacity, term, status
        FROM course WHERE id = %s
        """,
        (course_id,),
    )
    if not course:
        return failure("Course was not found.", 404)
    course["schedule"] = query_all(
        """
        SELECT weekday, TIME_FORMAT(start_time, '%%H:%%i:%%s') AS startTime,
               TIME_FORMAT(end_time, '%%H:%%i:%%s') AS endTime, room
        FROM course_schedule WHERE course_id = %s ORDER BY weekday, start_time
        """,
        (course_id,),
    )
    return success(course)


@admin_bp.patch("/courses/<int:course_id>")
@require_auth("admin")
def update_course(course_id):
    values = _course_values(json_body())
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM course WHERE id = %s FOR UPDATE", (course_id,))
        if not cursor.fetchone():
            connection.rollback()
            return failure("Course was not found.", 404)
        cursor.execute(
            "SELECT COUNT(*) AS total FROM enrollment WHERE course_id = %s AND status = 'enrolled'",
            (course_id,),
        )
        if values[6] < cursor.fetchone()["total"]:
            connection.rollback()
            return failure("Capacity cannot be lower than the current enrollment count.", 409)
        cursor.execute(
            """
            UPDATE course
            SET code = %s, title = %s, description = %s, category_id = %s,
                teacher_id = %s, credits = %s, capacity = %s, term = %s, status = %s
            WHERE id = %s
            """,
            (*values[:9], course_id),
        )
        replace_course_schedule(cursor, course_id, values[9])
        _write_log(cursor, "update", "course", course_id)
    connection.commit()
    return success(None, "Course updated.")


@admin_bp.patch("/courses/<int:course_id>/teacher")
@require_auth("admin")
def assign_teacher(course_id):
    payload = json_body()
    teacher_id = optional_id(payload.get("teacherId"), "Teacher")
    if teacher_id:
        teacher = query_one(
            """
            SELECT u.id FROM sys_user u JOIN sys_role r ON r.id = u.role_id
            WHERE u.id = %s AND r.code = 'teacher' AND u.status = 'active'
            """,
            (teacher_id,),
        )
        if not teacher:
            return failure("An active teacher must be selected.", 400)
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM course WHERE id = %s FOR UPDATE", (course_id,))
        if not cursor.fetchone():
            connection.rollback()
            return failure("Course was not found.", 404)
        cursor.execute("UPDATE course SET teacher_id = %s WHERE id = %s", (teacher_id, course_id))
        _write_log(cursor, "assign-teacher", "course", course_id, {"teacherId": teacher_id})
    connection.commit()
    return success(None, "Teacher assignment updated.")


@admin_bp.delete("/courses/<int:course_id>")
@require_auth("admin")
def delete_course(course_id):
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM course WHERE id = %s FOR UPDATE", (course_id,))
        if not cursor.fetchone():
            connection.rollback()
            return failure("Course was not found.", 404)
        cursor.execute(
            "SELECT COUNT(*) AS total FROM enrollment WHERE course_id = %s AND status = 'enrolled'",
            (course_id,),
        )
        if cursor.fetchone()["total"]:
            connection.rollback()
            return failure("Courses with active enrollments cannot be deleted.", 409)
        cursor.execute("DELETE FROM course WHERE id = %s", (course_id,))
        _write_log(cursor, "delete", "course", course_id)
    connection.commit()
    return success(None, "Course deleted.")


@admin_bp.get("/enrollments")
@require_auth("admin")
def list_enrollments():
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    course_id = request.args.get("courseId", type=int)
    conditions = ["1 = 1"]
    params = []
    if keyword:
        pattern = f"%{keyword}%"
        conditions.append(
            "(s.nickname LIKE %s OR s.username LIKE %s OR sp.student_no LIKE %s "
            "OR c.code LIKE %s OR c.title LIKE %s)"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern])
    if status in ("enrolled", "dropped"):
        conditions.append("e.status = %s")
        params.append(status)
    if course_id:
        conditions.append("e.course_id = %s")
        params.append(course_id)
    where_clause = " AND ".join(conditions)
    joins = """
        FROM enrollment e
        JOIN sys_user s ON s.id = e.student_id
        LEFT JOIN student_profile sp ON sp.user_id = s.id
        JOIN course c ON c.id = e.course_id
        LEFT JOIN sys_user t ON t.id = c.teacher_id
    """
    total = query_one(f"SELECT COUNT(*) AS total {joins} WHERE {where_clause}", tuple(params))["total"]
    records = query_all(
        f"""
        SELECT e.id, e.enrolled_at, e.dropped_at, e.status,
               CASE e.status WHEN 'enrolled' THEN 'Enrolled' ELSE 'Dropped' END AS status_name,
               s.id AS student_id, s.username AS student_username, s.nickname AS student_name,
               c.id AS course_id, c.code AS course_code, c.title AS course_title,
               t.nickname AS teacher_name, gr.score, gr.letter_grade
        {joins}
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE {where_clause}
        ORDER BY e.enrolled_at DESC
        LIMIT %s OFFSET %s
        """,
        tuple([*params, size, offset]),
    )
    return success(page_result(records, total, page, size))


@admin_bp.delete("/enrollments/<int:enrollment_id>")
@require_auth("admin")
def delete_enrollment(enrollment_id):
    row = query_one("SELECT id FROM enrollment WHERE id = %s", (enrollment_id,))
    if not row:
        return failure("Enrollment was not found.", 404)
    with get_db().cursor() as cursor:
        _write_log(cursor, "delete-error-record", "enrollment", enrollment_id)
        cursor.execute("DELETE FROM enrollment WHERE id = %s", (enrollment_id,))
    get_db().commit()
    return success(None, "Enrollment record deleted.")
