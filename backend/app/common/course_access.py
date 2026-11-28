from app.common.db import query_one


def get_course_for_teacher(course_id, teacher_id):
    return query_one(
        "SELECT * FROM course WHERE id = %s AND teacher_id = %s",
        (course_id, teacher_id),
    )


def replace_course_schedule(cursor, course_id, schedule):
    cursor.execute("DELETE FROM course_schedule WHERE course_id = %s", (course_id,))
    for item in schedule:
        cursor.execute(
            """
            INSERT INTO course_schedule (course_id, weekday, start_time, end_time, room)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                course_id,
                int(item["weekday"]),
                item["startTime"],
                item["endTime"],
                (item.get("room") or "").strip() or None,
            ),
        )
