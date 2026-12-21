"""Flask web app: Exam Timetable Generator using Graph Coloring.

Run:  python app.py   then open http://127.0.0.1:5000
"""

import os
from datetime import date

from flask import Flask, jsonify, request, send_from_directory

from timetable.coloring import (
    BACKTRACK_MAX_VERTICES, SearchLimitExceeded, run_algorithm,
)
from timetable.graph_builder import (
    build_conflict_graph, edge_count, parse_enrollment_csv, parse_enrollment_text,
)
from timetable.scheduler import build_timetable, student_schedule

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "datasets")

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.json.sort_keys = False  # keep algorithm order as requested


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/datasets")
def datasets():
    items = []
    for name in sorted(os.listdir(DATASET_DIR)):
        if name.endswith(".txt"):
            with open(os.path.join(DATASET_DIR, name), encoding="utf-8") as f:
                items.append({"name": name, "content": f.read()})
    return jsonify(items)


@app.route("/api/solve", methods=["POST"])
def solve():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    fmt = data.get("format", "text")
    algorithms = data.get("algorithms") or ["welsh_powell", "dsatur", "backtracking"]

    try:
        enrollments = parse_enrollment_csv(text) if fmt == "csv" else parse_enrollment_text(text)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    try:
        start = date.fromisoformat(data["start_date"]) if data.get("start_date") else date.today()
    except ValueError:
        return jsonify({"error": "Start date must be YYYY-MM-DD"}), 400
    sessions = [s.strip() for s in data.get("sessions", []) if s.strip()] or None
    skip_weekends = bool(data.get("skip_weekends", True))

    graph, weights = build_conflict_graph(enrollments)

    results = {}
    for name in algorithms:
        if name == "backtracking" and len(graph) > BACKTRACK_MAX_VERTICES:
            results[name] = {"algorithm": "Backtracking (exact)", "skipped":
                             f"Skipped: exact search is exponential, limited to "
                             f"{BACKTRACK_MAX_VERTICES} courses (this input has {len(graph)})."}
            continue
        try:
            res = run_algorithm(name, graph)
        except SearchLimitExceeded:
            results[name] = {"algorithm": "Backtracking (exact)",
                             "skipped": "Stopped: search step limit reached (input too hard)."}
            continue
        except KeyError:
            return jsonify({"error": f"Unknown algorithm '{name}'"}), 400
        tt = build_timetable(res["coloring"], enrollments, start, sessions, skip_weekends)
        res["timetable"] = tt
        res["students"] = student_schedule(res["coloring"], enrollments, tt)
        results[name] = res

    return jsonify({
        "stats": {
            "students": len(enrollments),
            "courses": len(graph),
            "conflicts": edge_count(graph),
            "max_degree": max((len(n) for n in graph.values()), default=0),
        },
        "nodes": [{"id": c, "degree": len(graph[c])} for c in sorted(graph)],
        "edges": [{"from": a, "to": b, "shared": w} for (a, b), w in sorted(weights.items())],
        "results": results,
    })


if __name__ == "__main__":
    app.run(debug=True)
