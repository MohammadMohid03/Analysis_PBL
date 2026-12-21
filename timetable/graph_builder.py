"""Build the course-conflict graph from student enrollments.

Input  : enrollments = {student_id: [course, course, ...]}
Output : graph = {course: set(neighbour courses)}
         weights = {(c1, c2): number of shared students}   (c1 < c2)

Two courses are joined by an edge when at least one student takes both,
so they must NOT be scheduled in the same exam slot.
"""

from itertools import combinations


def parse_enrollment_text(text):
    """Parse lines of the form  `Student: Course1, Course2, ...`.

    Blank lines and lines starting with '#' are ignored.
    Raises ValueError with the line number on malformed input.
    """
    enrollments = {}
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Line {line_no}: expected 'Student: Course1, Course2'")
        student, courses_part = line.split(":", 1)
        student = student.strip()
        courses = [c.strip() for c in courses_part.split(",") if c.strip()]
        if not student:
            raise ValueError(f"Line {line_no}: student name is empty")
        if not courses:
            raise ValueError(f"Line {line_no}: student '{student}' has no courses")
        # merge duplicates of the same student, keep order, drop repeats
        existing = enrollments.setdefault(student, [])
        for c in courses:
            if c not in existing:
                existing.append(c)
    if not enrollments:
        raise ValueError("No enrollments found")
    return enrollments


def parse_enrollment_csv(text):
    """Parse CSV with rows `student,course` (optional header row)."""
    lines = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        row = raw.strip()
        if not row:
            continue
        parts = [p.strip() for p in row.split(",")]
        if len(parts) < 2:
            raise ValueError(f"CSV line {line_no}: expected 'student,course'")
        if line_no == 1 and parts[0].lower() in ("student", "student_id", "name"):
            continue  # header
        lines.append(f"{parts[0]}: {parts[1]}")
    return parse_enrollment_text("\n".join(lines))


def build_conflict_graph(enrollments):
    """Return (graph, weights).

    Time : O(S * k^2)  where S = students, k = max courses per student
    Space: O(V + E)
    """
    graph = {}
    weights = {}
    for courses in enrollments.values():
        for c in courses:
            graph.setdefault(c, set())
        for a, b in combinations(courses, 2):
            graph[a].add(b)
            graph[b].add(a)
            key = (a, b) if a < b else (b, a)
            weights[key] = weights.get(key, 0) + 1
    return graph, weights


def edge_count(graph):
    return sum(len(n) for n in graph.values()) // 2
