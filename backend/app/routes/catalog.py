from flask import Blueprint, g, request

from app.common.auth import require_auth
from app.common.db import paginate, query_all, query_one
from app.common.response import page_result, success

catalog_bp = Blueprint("catalog", __name__)


@catalog_bp.get("")
@require_auth("student")
def list_courses():
    page, size, offset = paginate(request.args.get("page"), request.args.get("size"))
    keyword = request.args.get("q", "").strip()
    term = request.args.get("term", "").strip()
    category_id = request.args.get("categoryId", type=int)
    conditions = ["c.status = 'active'"]
    params = []
    if keyword:
        conditions.append("(c.code LIKE %s OR c.title LIKE %s OR u.nickname LIKE %s)")
        pattern = f"%{keyword}%"
        params.extend([pattern, pattern, pattern])
    if term:
        conditions.append("c.term = %s")
        params.append(term)
    if category_id:
        conditions.append("c.category_id = %s")
        params.append(category_id)
    where_clause = " AND ".join(conditions)
    total = query_one(
        f"""
        SELECT COUNT(*) AS total
        FROM course c
        LEFT JOIN sys_user u ON u.id = c.teacher_id
        WHERE {where_clause}
        """,
        tuple(params),
    )["total"]
    records = query_all(
        f"""
        SELECT c.id, c.code, c.title, c.description, c.credits, c.capacity, c.term,
               c.status, 'Active' AS status_name,
               cc.name AS category_name, u.nickname AS teacher_name,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.id END) AS enrolled_count,
               CASE WHEN mine.status = 'enrolled' THEN 1 ELSE 0 END AS is_enrolled
        FROM course c
        LEFT JOIN course_category cc ON cc.id = c.category_id
        LEFT JOIN sys_user u ON u.id = c.teacher_id
        LEFT JOIN enrollment e ON e.course_id = c.id
        LEFT JOIN enrollment mine ON mine.course_id = c.id AND mine.student_id = %s
        WHERE {where_clause}
        GROUP BY c.id, mine.status, cc.name, u.nickname
        ORDER BY c.term DESC, c.code
        LIMIT %s OFFSET %s
        """,
        tuple([g.current_user["id"], *params, size, offset]),
    )
    return success(page_result(records, total, page, size))


@catalog_bp.get("/categories")
@require_auth("student")
def list_categories():
    return success(query_all("SELECT id, code, name FROM course_category ORDER BY name"))


@catalog_bp.get("/<int:course_id>")
@require_auth("student")
def get_course(course_id):
    course = query_one(
        """
        SELECT c.id, c.code, c.title, c.description, c.credits, c.capacity, c.term,
               c.status, 'Active' AS status_name, cc.name AS category_name,
               u.nickname AS teacher_name,
               COUNT(DISTINCT CASE WHEN e.status = 'enrolled' THEN e.id END) AS enrolled_count,
               CASE WHEN mine.status = 'enrolled' THEN 1 ELSE 0 END AS is_enrolled
        FROM course c
        LEFT JOIN course_category cc ON cc.id = c.category_id
        LEFT JOIN sys_user u ON u.id = c.teacher_id
        LEFT JOIN enrollment e ON e.course_id = c.id
        LEFT JOIN enrollment mine ON mine.course_id = c.id AND mine.student_id = %s
        WHERE c.id = %s AND c.status = 'active'
        GROUP BY c.id, mine.status, cc.name, u.nickname
        """,
        (g.current_user["id"], course_id),
    )
    if course is None:
        from app.common.response import failure

        return failure("Course was not found.", 404)
    course["schedule"] = query_all(
        """
        SELECT weekday,
               TIME_FORMAT(start_time, '%%H:%%i:%%s') AS startTime,
               TIME_FORMAT(end_time, '%%H:%%i:%%s') AS endTime,
               room
        FROM course_schedule
        WHERE course_id = %s
        ORDER BY weekday, start_time
        """,
        (course_id,),
    )
    return success(course)
