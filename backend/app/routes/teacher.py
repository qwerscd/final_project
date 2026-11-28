from decimal import Decimal, InvalidOperation

from flask import Blueprint, g, request

from app.common.auth import require_auth
from app.common.course_access import get_course_for_teacher, replace_course_schedule
from app.common.db import get_db, paginate, query_all, query_one
from app.common.payload import json_body, normalize_time, optional_id, required_text
from app.common.response import failure, page_result, success
from app.services.grade_service import letter_grade_for_score

teacher_bp = Blueprint("teacher", __name__)


def _course_values(payload):
    code = required_text(payload, "code", "Course code", 40).upper()
    title = required_text(payload, "title", "Course title", 180)
    term = required_text(payload, "term", "Term", 40)
    description = (payload.get("description") or "").strip() or None
    category_id = optional_id(payload.get("categoryId"), "Category")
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
    return code, title, description, category_id, credits, capacity, term, status, schedule


@teacher_bp.get("/dashboard")
@require_auth("teacher")
def dashboard():
    summary = query_one(
        """
        SELECT COUNT(DISTINCT c.id) AS course_count,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.student_id END) AS student_count,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.id END) AS enrollment_count,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' AND gr.score IS NOT NULL THEN e.id END) AS graded_count,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' AND gr.score >= 60 THEN e.id END) AS passed_count,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' AND gr.score < 60 THEN e.id END) AS failed_count,
               ROUND(AVG(CASE WHEN e.status = 'enrolled' THEN gr.score END), 2) AS average_score
        FROM course c
        LEFT JOIN enrollment e ON e.course_id = c.id
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE c.teacher_id = %s
        """,
        (g.current_user["id"],),
    )
    courses = query_all(
        """
        SELECT c.id, c.code, c.title, c.term, c.capacity, c.status,
               CASE c.status WHEN 'active' THEN 'Active' ELSE 'Inactive' END AS status_name,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.id END) AS enrolled_count,
               GREATEST(
                   c.capacity - COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.id END),
                   0
               ) AS available_seats
        FROM course c
        LEFT JOIN enrollment e ON e.course_id = c.id
        WHERE c.teacher_id = %s
        GROUP BY c.id
        ORDER BY c.term DESC, c.code
        LIMIT 6
        """,
        (g.current_user["id"],),
    )
    return success({"summary": summary, "courses": courses})


@teacher_bp.get("/categories")
@require_auth("teacher")
def categories():
    return success(query_all("SELECT id, name FROM course_category ORDER BY name"))


@teacher_bp.get("/courses")
@require_auth("teacher")
def list_courses():
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    conditions = ["c.teacher_id = %s"]
    params = [g.current_user["id"]]
    if keyword:
        pattern = f"%{keyword}%"
        conditions.append("(c.code LIKE %s OR c.title LIKE %s)")
        params.extend([pattern, pattern])
    if request.args.get("status") in ("active", "inactive"):
        conditions.append("c.status = %s")
        params.append(request.args["status"])
    where_clause = " AND ".join(conditions)
    total = query_one(
        f"SELECT COUNT(*) AS total FROM course c WHERE {where_clause}",
        tuple(params),
    )["total"]
    records = query_all(
        f"""
        SELECT c.id, c.code, c.title, c.description, c.category_id,
               cc.name AS category_name, c.credits, c.capacity, c.term,
               c.status, CASE c.status WHEN 'active' THEN 'Active' ELSE 'Inactive' END AS status_name,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.id END) AS enrolled_count
        FROM course c
        LEFT JOIN course_category cc ON cc.id = c.category_id
        LEFT JOIN enrollment e ON e.course_id = c.id
        WHERE {where_clause}
        GROUP BY c.id, cc.name
        ORDER BY c.term DESC, c.code
        LIMIT %s OFFSET %s
        """,
        tuple([*params, size, offset]),
    )
    return success(page_result(records, total, page, size))


@teacher_bp.post("/courses")
@require_auth("teacher")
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
            (*values[:4], g.current_user["id"], *values[4:8], g.current_user["id"]),
        )
        course_id = cursor.lastrowid
        replace_course_schedule(cursor, course_id, values[8])
    connection.commit()
    return success({"id": course_id}, "Course created.")


@teacher_bp.get("/courses/<int:course_id>")
@require_auth("teacher")
def get_course(course_id):
    course = get_course_for_teacher(course_id, g.current_user["id"])
    if not course:
        return failure("Course was not found.", 404)
    course["schedule"] = query_all(
        """
        SELECT weekday, TIME_FORMAT(start_time, '%%H:%%i:%%s') AS startTime,
               TIME_FORMAT(end_time, '%%H:%%i:%%s') AS endTime, room
        FROM course_schedule
        WHERE course_id = %s
        ORDER BY weekday, start_time
        """,
        (course_id,),
    )
    return success(course)


@teacher_bp.patch("/courses/<int:course_id>")
@require_auth("teacher")
def update_course(course_id):
    values = _course_values(json_body())
    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM course WHERE id = %s AND teacher_id = %s FOR UPDATE",
            (course_id, g.current_user["id"]),
        )
        if not cursor.fetchone():
            connection.rollback()
            return failure("Course was not found.", 404)
        cursor.execute(
            "SELECT COUNT(*) AS total FROM enrollment WHERE course_id = %s AND status = 'enrolled'",
            (course_id,),
        )
        if values[5] < cursor.fetchone()["total"]:
            connection.rollback()
            return failure("Capacity cannot be lower than the current enrollment count.", 409)
        cursor.execute(
            """
            UPDATE course
            SET code = %s, title = %s, description = %s, category_id = %s,
                credits = %s, capacity = %s, term = %s, status = %s
            WHERE id = %s AND teacher_id = %s
            """,
            (*values[:8], course_id, g.current_user["id"]),
        )
        replace_course_schedule(cursor, course_id, values[8])
    connection.commit()
    return success(None, "Course updated.")


@teacher_bp.get("/courses/<int:course_id>/students")
@require_auth("teacher")
def course_students(course_id):
    if not get_course_for_teacher(course_id, g.current_user["id"]):
        return failure("Course was not found.", 404)
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    conditions = ["e.course_id = %s", "e.status = 'enrolled'"]
    params = [course_id]
    if keyword:
        pattern = f"%{keyword}%"
        conditions.append("(u.nickname LIKE %s OR u.username LIKE %s OR sp.student_no LIKE %s)")
        params.extend([pattern, pattern, pattern])
    where_clause = " AND ".join(conditions)
    total = query_one(
        f"""
        SELECT COUNT(*) AS total
        FROM enrollment e JOIN sys_user u ON u.id = e.student_id
        LEFT JOIN student_profile sp ON sp.user_id = u.id
        WHERE {where_clause}
        """,
        tuple(params),
    )["total"]
    records = query_all(
        f"""
        SELECT e.id AS enrollment_id, u.id AS student_id, u.nickname,
               sp.student_no, sp.major, u.email, e.enrolled_at,
               gr.id AS grade_record_id, gr.score, gr.letter_grade, gr.remarks,
               CASE
                   WHEN gr.score IS NULL THEN 'Pending'
                   WHEN gr.score >= 60 THEN 'Passed'
                   ELSE 'Failed'
               END AS grade_status_name
        FROM enrollment e
        JOIN sys_user u ON u.id = e.student_id
        LEFT JOIN student_profile sp ON sp.user_id = u.id
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE {where_clause}
        ORDER BY u.nickname
        LIMIT %s OFFSET %s
        """,
        tuple([*params, size, offset]),
    )
    return success(page_result(records, total, page, size))


@teacher_bp.put("/courses/<int:course_id>/students/<int:student_id>/grade")
@require_auth("teacher")
def save_grade(course_id, student_id):
    if not get_course_for_teacher(course_id, g.current_user["id"]):
        return failure("Course was not found.", 404)
    payload = json_body()
    try:
        score = Decimal(str(payload.get("score")))
    except (InvalidOperation, TypeError):
        return failure("Score must be a number between 0 and 100.", 400)
    if not score.is_finite() or score < 0 or score > 100:
        return failure("Score must be between 0 and 100.", 400)
    remarks_value = payload.get("remarks")
    if remarks_value is not None and not isinstance(remarks_value, str):
        return failure("Remarks must be text.", 400)
    remarks = (remarks_value or "").strip() or None
    if remarks and len(remarks) > 500:
        return failure("Remarks must be 500 characters or fewer.", 400)
    letter_grade = letter_grade_for_score(score)

    connection = get_db()
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT e.id AS enrollment_id, gr.id AS grade_record_id,
                   gr.score AS previous_score, gr.remarks AS previous_remarks
            FROM enrollment e
            LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
            WHERE e.course_id = %s AND e.student_id = %s AND e.status = 'enrolled'
            FOR UPDATE
            """,
            (course_id, student_id),
        )
        enrollment = cursor.fetchone()
        if enrollment is None:
            connection.rollback()
            return failure("Active enrollment was not found.", 404)
        if enrollment["grade_record_id"]:
            cursor.execute(
                """
                UPDATE grade_record
                SET score = %s, letter_grade = %s, remarks = %s, graded_by = %s
                WHERE id = %s
                """,
                (score, letter_grade, remarks, g.current_user["id"], enrollment["grade_record_id"]),
            )
            grade_record_id = enrollment["grade_record_id"]
        else:
            cursor.execute(
                """
                INSERT INTO grade_record (enrollment_id, score, letter_grade, remarks, graded_by)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (enrollment["enrollment_id"], score, letter_grade, remarks, g.current_user["id"]),
            )
            grade_record_id = cursor.lastrowid
        cursor.execute(
            """
            INSERT INTO grade_audit_log
                (grade_record_id, previous_score, new_score, previous_remarks, new_remarks, changed_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                grade_record_id,
                enrollment["previous_score"],
                score,
                enrollment["previous_remarks"],
                remarks,
                g.current_user["id"],
            ),
        )
    connection.commit()
    return success(None, "Grade saved.")


@teacher_bp.get("/courses/<int:course_id>/students/<int:student_id>/grade-history")
@require_auth("teacher")
def grade_history(course_id, student_id):
    if not get_course_for_teacher(course_id, g.current_user["id"]):
        return failure("Course was not found.", 404)
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    total = query_one(
        """
        SELECT COUNT(*) AS total
        FROM grade_audit_log al
        JOIN grade_record gr ON gr.id = al.grade_record_id
        JOIN enrollment e ON e.id = gr.enrollment_id
        WHERE e.course_id = %s AND e.student_id = %s
        """,
        (course_id, student_id),
    )["total"]
    rows = query_all(
        """
        SELECT al.previous_score, al.new_score, al.previous_remarks,
               al.new_remarks, al.changed_at, u.nickname AS changed_by_name
        FROM grade_audit_log al
        JOIN grade_record gr ON gr.id = al.grade_record_id
        JOIN enrollment e ON e.id = gr.enrollment_id
        JOIN sys_user u ON u.id = al.changed_by
        WHERE e.course_id = %s AND e.student_id = %s
        ORDER BY al.changed_at DESC
        LIMIT %s OFFSET %s
        """,
        (course_id, student_id, size, offset),
    )
    return success(page_result(rows, total, page, size))
