from flask import Blueprint, g, request

from app.common.auth import require_auth
from app.common.db import get_db, paginate, query_all, query_one
from app.common.response import failure, page_result, success

student_bp = Blueprint("student", __name__)


@student_bp.get("/dashboard")
@require_auth("student")
def dashboard():
    summary = query_one(
        """
        SELECT COUNT(DISTINCT e.id) AS selected_courses,
               COUNT(DISTINCT CASE WHEN gr.score IS NOT NULL THEN e.id END) AS graded_courses,
               ROUND(AVG(gr.score), 2) AS average_score,
               COUNT(DISTINCT CASE WHEN gr.score >= 60 THEN e.id END) AS passed_courses
        FROM enrollment e
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE e.student_id = %s AND e.status = 'enrolled'
        """,
        (g.current_user["id"],),
    )
    grade_distribution = query_one(
        """
        SELECT COUNT(DISTINCT CASE WHEN gr.score IS NULL THEN e.id END) AS pending_count,
               COUNT(DISTINCT CASE WHEN gr.score >= 60 THEN e.id END) AS passed_count,
               COUNT(DISTINCT CASE WHEN gr.score < 60 THEN e.id END) AS failed_count
        FROM enrollment e
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE e.student_id = %s AND e.status = 'enrolled'
        """,
        (g.current_user["id"],),
    )
    course_scores = query_all(
        """
        SELECT c.code, c.title, gr.score
        FROM enrollment e
        JOIN course c ON c.id = e.course_id
        JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE e.student_id = %s AND e.status = 'enrolled' AND gr.score IS NOT NULL
        ORDER BY e.enrolled_at DESC, c.code
        LIMIT 8
        """,
        (g.current_user["id"],),
    )
    recent_courses = query_all(
        """
        SELECT c.id, c.code, c.title, c.term, u.nickname AS teacher_name,
               gr.score,
               CASE
                   WHEN gr.score IS NULL THEN 'Pending'
                   WHEN gr.score >= 60 THEN 'Passed'
                   ELSE 'Failed'
               END AS grade_status_name
        FROM enrollment e
        JOIN course c ON c.id = e.course_id
        LEFT JOIN sys_user u ON u.id = c.teacher_id
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE e.student_id = %s AND e.status = 'enrolled'
        ORDER BY e.enrolled_at DESC
        LIMIT 5
        """,
        (g.current_user["id"],),
    )
    return success({
        "summary": summary,
        "gradeDistribution": grade_distribution,
        "courseScores": course_scores,
        "recentCourses": recent_courses,
    })


@student_bp.get("/courses")
@require_auth("student")
def my_courses():
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    conditions = ["e.student_id = %s", "e.status = 'enrolled'"]
    params = [g.current_user["id"]]
    if keyword:
        pattern = f"%{keyword}%"
        conditions.append("(c.code LIKE %s OR c.title LIKE %s OR u.nickname LIKE %s)")
        params.extend([pattern, pattern, pattern])
    where_clause = " AND ".join(conditions)
    total = query_one(
        f"""
        SELECT COUNT(*) AS total
        FROM enrollment e
        JOIN course c ON c.id = e.course_id
        LEFT JOIN sys_user u ON u.id = c.teacher_id
        WHERE {where_clause}
        """,
        tuple(params),
    )["total"]
    records = query_all(
        f"""
        SELECT e.id AS enrollment_id, e.enrolled_at, c.id AS course_id,
               c.code, c.title, c.credits, c.term, u.nickname AS teacher_name,
               gr.score, gr.letter_grade,
               CASE
                   WHEN gr.score IS NULL THEN 'Pending'
                   WHEN gr.score >= 60 THEN 'Passed'
                   ELSE 'Failed'
               END AS grade_status_name
        FROM enrollment e
        JOIN course c ON c.id = e.course_id
        LEFT JOIN sys_user u ON u.id = c.teacher_id
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE {where_clause}
        ORDER BY e.enrolled_at DESC
        LIMIT %s OFFSET %s
        """,
        tuple([*params, size, offset]),
    )
    return success(page_result(records, total, page, size))


@student_bp.post("/courses/<int:course_id>/enroll")
@require_auth("student")
def enroll(course_id):
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, capacity, status FROM course WHERE id = %s FOR UPDATE",
                (course_id,),
            )
            course = cursor.fetchone()
            if course is None or course["status"] != "active":
                connection.rollback()
                return failure("Course is not available for enrollment.", 404)

            cursor.execute(
                "SELECT id, status FROM enrollment WHERE student_id = %s AND course_id = %s FOR UPDATE",
                (g.current_user["id"], course_id),
            )
            existing = cursor.fetchone()
            if existing and existing["status"] == "enrolled":
                connection.rollback()
                return failure("You are already enrolled in this course.", 409)

            cursor.execute(
                "SELECT COUNT(*) AS total FROM enrollment WHERE course_id = %s AND status = 'enrolled'",
                (course_id,),
            )
            enrolled_count = cursor.fetchone()["total"]
            if enrolled_count >= course["capacity"]:
                connection.rollback()
                return failure("This course has reached its capacity.", 409)

            if existing:
                cursor.execute(
                    """
                    UPDATE enrollment
                    SET status = 'enrolled', enrolled_at = UTC_TIMESTAMP(), dropped_at = NULL
                    WHERE id = %s
                    """,
                    (existing["id"],),
                )
            else:
                cursor.execute(
                    "INSERT INTO enrollment (student_id, course_id) VALUES (%s, %s)",
                    (g.current_user["id"], course_id),
                )
        connection.commit()
        return success(None, "Course selected.")
    except Exception:
        connection.rollback()
        raise


@student_bp.delete("/courses/<int:course_id>/enroll")
@require_auth("student")
def drop_course(course_id):
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id FROM enrollment
                WHERE student_id = %s AND course_id = %s AND status = 'enrolled'
                FOR UPDATE
                """,
                (g.current_user["id"], course_id),
            )
            enrollment = cursor.fetchone()
            if enrollment is None:
                connection.rollback()
                return failure("Active enrollment was not found.", 404)
            cursor.execute(
                "SELECT id FROM grade_record WHERE enrollment_id = %s FOR UPDATE",
                (enrollment["id"],),
            )
            if cursor.fetchone():
                connection.rollback()
                return failure("A course with a recorded grade cannot be dropped.", 409)
            cursor.execute(
                "UPDATE enrollment SET status = 'dropped', dropped_at = UTC_TIMESTAMP() WHERE id = %s",
                (enrollment["id"],),
            )
        connection.commit()
        return success(None, "Course dropped.")
    except Exception:
        connection.rollback()
        raise


@student_bp.get("/grades")
@require_auth("student")
def grades():
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    conditions = ["e.student_id = %s", "e.status = 'enrolled'"]
    params = [g.current_user["id"]]
    if keyword:
        pattern = f"%{keyword}%"
        conditions.append("(c.code LIKE %s OR c.title LIKE %s)")
        params.extend([pattern, pattern])
    where_clause = " AND ".join(conditions)
    total = query_one(
        f"""
        SELECT COUNT(*) AS total
        FROM enrollment e JOIN course c ON c.id = e.course_id
        WHERE {where_clause}
        """,
        tuple(params),
    )["total"]
    records = query_all(
        f"""
        SELECT c.id AS course_id, c.code, c.title, c.credits, c.term,
               gr.score, gr.letter_grade, gr.remarks, gr.updated_at,
               CASE
                   WHEN gr.score IS NULL THEN 'Pending'
                   WHEN gr.score >= 60 THEN 'Passed'
                   ELSE 'Failed'
               END AS grade_status_name
        FROM enrollment e
        JOIN course c ON c.id = e.course_id
        LEFT JOIN grade_record gr ON gr.enrollment_id = e.id
        WHERE {where_clause}
        ORDER BY c.term DESC, c.code
        LIMIT %s OFFSET %s
        """,
        tuple([*params, size, offset]),
    )
    return success(page_result(records, total, page, size))
