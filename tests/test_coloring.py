import os
import random
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from timetable.coloring import (  # noqa: E402
    backtracking, dsatur, is_valid_coloring, run_algorithm, welsh_powell,
)
from timetable.graph_builder import (  # noqa: E402
    build_conflict_graph, edge_count, parse_enrollment_csv, parse_enrollment_text,
)
from timetable.scheduler import build_timetable, student_schedule  # noqa: E402


def load(name):
    with open(os.path.join(ROOT, "datasets", name), encoding="utf-8") as f:
        enr = parse_enrollment_text(f.read())
    graph, _ = build_conflict_graph(enr)
    return enr, graph


ALL = [welsh_powell, dsatur, backtracking]


# ---------------- parsing / graph building ----------------
def test_parse_text_and_merge_duplicates():
    enr = parse_enrollment_text("A: X, Y\n# comment\n\nA: Y, Z\nB: X")
    assert enr == {"A": ["X", "Y", "Z"], "B": ["X"]}


def test_parse_errors():
    with pytest.raises(ValueError):
        parse_enrollment_text("no colon here")
    with pytest.raises(ValueError):
        parse_enrollment_text("A: ")
    with pytest.raises(ValueError):
        parse_enrollment_text("")


def test_parse_csv():
    enr = parse_enrollment_csv("student,course\nA,X\nA,Y\nB,Y")
    assert enr == {"A": ["X", "Y"], "B": ["Y"]}


def test_conflict_graph_small():
    enr, graph = load("1_small_dry_run.txt")
    assert len(graph) == 6
    assert edge_count(graph) == 8
    assert graph["CS101"] == {"MTH101", "PHY101", "ENG101"}
    _, weights = build_conflict_graph({"a": ["X", "Y"], "b": ["Y", "X"]})
    assert weights == {("X", "Y"): 2}


# ---------------- correctness on the datasets ----------------
@pytest.mark.parametrize("algo", ALL)
@pytest.mark.parametrize("dataset", [
    "1_small_dry_run.txt", "2_medium_university.txt",
    "3_crown_worst_case.txt", "4_dense_complete.txt",
])
def test_valid_coloring(algo, dataset):
    _, graph = load(dataset)
    res = algo(graph)
    assert is_valid_coloring(graph, res["coloring"])


def test_small_dataset_results():
    _, graph = load("1_small_dry_run.txt")
    # CS101, MTH101, PHY101 form a triangle -> at least 3 slots
    assert backtracking(graph)["num_colors"] == 3
    assert welsh_powell(graph)["num_colors"] == 3
    assert dsatur(graph)["num_colors"] == 3


def test_crown_graph_greedy_is_not_optimal():
    _, graph = load("3_crown_worst_case.txt")
    assert welsh_powell(graph)["num_colors"] == 4
    assert dsatur(graph)["num_colors"] == 2          # DSatur is exact on bipartite graphs
    assert backtracking(graph)["num_colors"] == 2


def test_complete_graph_needs_all_slots():
    _, graph = load("4_dense_complete.txt")
    for algo in ALL:
        assert algo(graph)["num_colors"] == 6


def test_edge_cases():
    for algo in ALL:
        assert algo({})["num_colors"] == 0
        assert algo({"A": set()})["num_colors"] == 1
        assert algo({"A": set(), "B": set()})["num_colors"] == 1


@pytest.mark.parametrize("seed", range(15))
def test_random_graphs_backtracking_is_never_worse(seed):
    rng = random.Random(seed)
    n = rng.randint(5, 12)
    p = rng.random()
    names = [f"C{i:02d}" for i in range(n)]
    graph = {v: set() for v in names}
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < p:
                graph[names[i]].add(names[j])
                graph[names[j]].add(names[i])
    exact = backtracking(graph)
    assert is_valid_coloring(graph, exact["coloring"])
    for algo in (welsh_powell, dsatur):
        res = algo(graph)
        assert is_valid_coloring(graph, res["coloring"])
        assert res["num_colors"] >= exact["num_colors"]
    # brute force check of optimality for tiny graphs
    if n <= 8:
        assert exact["num_colors"] == _brute_force_chromatic(graph)


def _brute_force_chromatic(graph):
    from itertools import product
    verts = list(graph)
    for k in range(1, len(verts) + 1):
        for combo in product(range(k), repeat=len(verts)):
            col = dict(zip(verts, combo))
            if is_valid_coloring(graph, col):
                return k
    return 0


# ---------------- timetable ----------------
def test_timetable_no_student_clash():
    enr, graph = load("2_medium_university.txt")
    res = run_algorithm("dsatur", graph)
    assert res["valid"]
    tt = build_timetable(res["coloring"], enr)
    assert len(tt) == res["num_colors"]
    for exams in student_schedule(res["coloring"], enr, tt).values():
        slots = [e["slot"] for e in exams]
        assert len(slots) == len(set(slots))


def test_timetable_skips_weekends():
    from datetime import date
    coloring = {"A": 0, "B": 1, "C": 2}
    tt = build_timetable(coloring, {"s": ["A", "B", "C"]}, start_date=date(2026, 12, 25),
                         sessions=["AM"])
    # 25 Dec 2026 is a Friday -> next exam is on Monday 28 Dec
    assert [t["date"] for t in tt] == ["2026-12-25", "2026-12-28", "2026-12-29"]
