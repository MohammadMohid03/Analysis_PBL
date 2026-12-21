"""Turn a coloring (color -> slot index) into a dated exam timetable."""

from datetime import date, timedelta

DEFAULT_SESSIONS = ["09:00 - 12:00", "14:00 - 17:00"]


def build_timetable(coloring, enrollments, start_date=None, sessions=None, skip_weekends=True):
    """Return a list of slots, each with its date, session and courses.

    coloring    : {course: color}
    enrollments : {student: [courses]}  (used to count students per exam)
    """
    sessions = sessions or DEFAULT_SESSIONS
    start = start_date or date.today()

    students_per_course = {}
    for courses in enrollments.values():
        for c in courses:
            students_per_course[c] = students_per_course.get(c, 0) + 1

    num_slots = (max(coloring.values()) + 1) if coloring else 0
    slots = []
    day = start
    session_idx = 0
    for s in range(num_slots):
        if session_idx == 0 and skip_weekends:
            while day.weekday() >= 5:  # 5 = Saturday, 6 = Sunday
                day += timedelta(days=1)
        courses = sorted(c for c, col in coloring.items() if col == s)
        slots.append({
            "slot": s + 1,
            "date": day.isoformat(),
            "weekday": day.strftime("%A"),
            "session": sessions[session_idx],
            "courses": [{"course": c, "students": students_per_course.get(c, 0)} for c in courses],
        })
        session_idx += 1
        if session_idx == len(sessions):
            session_idx = 0
            day += timedelta(days=1)
    return slots


def student_schedule(coloring, enrollments, timetable):
    """For each student, list their exams in slot order (shows no clashes)."""
    by_slot = {t["slot"]: t for t in timetable}
    result = {}
    for student, courses in enrollments.items():
        exams = sorted(courses, key=lambda c: coloring[c])
        result[student] = [
            {
                "course": c,
                "slot": coloring[c] + 1,
                "date": by_slot[coloring[c] + 1]["date"],
                "session": by_slot[coloring[c] + 1]["session"],
            }
            for c in exams
        ]
    return result
