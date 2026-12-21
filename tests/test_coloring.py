import os
import random
import sys
from itertools import product

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from timetable.coloring import (  # noqa: E402
    bfs_two_coloring, greedy_coloring, is_valid_coloring, merge_sort, schedule,
)
from timetable.graph_builder import (  # noqa: E402
    build_conflict_graph, edge_count, parse_enrollment_csv, parse_enrollment_text,
)
from timetable.scheduler import build_timetable, student_schedule  # noqa: E402

DATASETS = ["1_small_dry_run.txt", "2_medium_university.txt",
            "3_crown_worst_case.txt", "4_dense_complete.txt"]


def load(name):
    with open(os.path.join(ROOT, "datasets", name), encoding="utf-8") as f:
        enr = parse_enrollment_text(f.read())
    graph, _ = build_conflict_graph(enr)
    return enr, graph


def random_graph(rng, n, p):
    names = [f"C{i:02d}" for i in range(n)]
    graph = {v: set() for v in names}
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < p:
                graph[names[i]].add(names[j])
                graph[names[j]].add(names[i])
    return graph


def brute_force_min_slots(graph):
    verts = list(graph)
    for k in range(1, len(verts) + 1):
        for combo in product(range(k), repeat=len(verts)):
            if is_valid_coloring(graph, dict(zip(verts, combo))):
                return k
    return 0


# ---------------- parsing / graph building ----------------
def test_parse_text_and_merge_duplicates():
    enr = parse_enrollment_text("A: X, Y\n# comment\n\nA: Y, Z\nB: X")
    assert enr == {"A": ["X", "Y", "Z"], "B": ["X"]}


def test_parse_errors():
    for bad in ["no colon here", "A: ", ""]:
        with pytest.raises(ValueError):
            parse_enrollment_text(bad)


def test_parse_csv():
    assert parse_enrollment_csv("student,course\nA,X\nA,Y\nB,Y") == {"A": ["X", "Y"], "B": ["Y"]}


def test_conflict_graph_small():
    _, graph = load("1_small_dry_run.txt")
    assert len(graph) == 6
    assert edge_count(graph) == 8
    assert graph["CS101"] == {"MTH101", "PHY101", "ENG101"}
    _, weights = build_conflict_graph({"a": ["X", "Y"], "b": ["Y", "X"]})
    assert weights == {("X", "Y"): 2}


# ---------------- merge sort ----------------
@pytest.mark.parametrize("seed", range(20))
def test_merge_sort_matches_builtin(seed):
    rng = random.Random(seed)
    data = [rng.randint(-50, 50) for _ in range(rng.randint(0, 60))]
    assert merge_sort(data, key=lambda x: x) == sorted(data)


def test_merge_sort_is_stable_and_counts():
    items = [("a", 2), ("b", 1), ("c", 2), ("d", 1)]
    counter = {"ops": 0}
    out = merge_sort(items, key=lambda t: t[1], counter=counter)
    assert out == [("b", 1), ("d", 1), ("a", 2), ("c", 2)]
    assert 0 < counter["ops"] <= 4 * 2  # at most n log2 n comparisons


def test_merge_sort_edge_cases():
    assert merge_sort([], key=lambda x: x) == []
    assert merge_sort([5], key=lambda x: x) == [5]
    assert merge_sort([3, 3, 3], key=lambda x: x) == [3, 3, 3]
    assert merge_sort([5, 4, 3, 2, 1], key=lambda x: x) == [1, 2, 3, 4, 5]


# ---------------- greedy ----------------
@pytest.mark.parametrize("dataset", DATASETS)
def test_greedy_valid_on_datasets(dataset):
    _, graph = load(dataset)
    assert is_valid_coloring(graph, greedy_coloring(graph)["coloring"])


def test_greedy_slot_counts():
    assert greedy_coloring(load("1_small_dry_run.txt")[1])["num_colors"] == 3
    assert greedy_coloring(load("3_crown_worst_case.txt")[1])["num_colors"] == 4  # not optimal
    assert greedy_coloring(load("4_dense_complete.txt")[1])["num_colors"] == 6


def test_greedy_upper_bound_max_degree_plus_one():
    rng = random.Random(1)
    for _ in range(30):
        g = random_graph(rng, rng.randint(1, 30), rng.random())
        res = greedy_coloring(g)
        assert is_valid_coloring(g, res["coloring"])
        assert res["num_colors"] <= max(len(n) for n in g.values()) + 1


@pytest.mark.parametrize("seed", range(15))
def test_greedy_never_beats_true_minimum(seed):
    rng = random.Random(seed)
    g = random_graph(rng, rng.randint(2, 7), rng.random())
    assert greedy_coloring(g)["num_colors"] >= brute_force_min_slots(g)


# ---------------- BFS ----------------
def test_bfs_detects_odd_cycle():
    _, graph = load("1_small_dry_run.txt")  # contains triangle CS101-MTH101-PHY101
    res = bfs_two_coloring(graph)
    assert res["bipartite"] is False
    assert res["coloring"] == {}
    a, b = res["conflict"]
    assert b in graph[a]


def test_bfs_finds_two_slots_on_crown_graph():
    _, graph = load("3_crown_worst_case.txt")
    res = bfs_two_coloring(graph)
    assert res["bipartite"] is True
    assert res["num_colors"] == 2
    assert is_valid_coloring(graph, res["coloring"])


def test_bfs_multiple_components_and_isolated():
    g = {"A": {"B"}, "B": {"A"}, "C": {"D"}, "D": {"C"}, "E": set()}
    res = bfs_two_coloring(g)
    assert res["bipartite"] and res["components"] == 3
    assert is_valid_coloring(g, res["coloring"])
    assert bfs_two_coloring({"A": set()})["num_colors"] == 1


@pytest.mark.parametrize("seed", range(20))
def test_bfs_agrees_with_brute_force(seed):
    rng = random.Random(100 + seed)
    g = random_graph(rng, rng.randint(2, 7), rng.random() * 0.6)
    res = bfs_two_coloring(g)
    assert res["bipartite"] == (brute_force_min_slots(g) <= 2)
    if res["bipartite"]:
        assert is_valid_coloring(g, res["coloring"])


# ---------------- final schedule ----------------
def test_schedule_chooses_bfs_when_better():
    _, graph = load("3_crown_worst_case.txt")
    run = schedule(graph)
    assert run["chosen"] == "bfs"
    assert run["bfs"]["num_colors"] == 2


def test_schedule_uses_greedy_when_two_slots_impossible():
    for name in ["1_small_dry_run.txt", "4_dense_complete.txt", "2_medium_university.txt"]:
        run = schedule(load(name)[1])
        assert run["chosen"] == "greedy"
        assert run["greedy"]["valid"]


def test_timetable_no_student_clash():
    enr, graph = load("2_medium_university.txt")
    res = schedule(graph)["greedy"]
    tt = build_timetable(res["coloring"], enr)
    assert len(tt) == res["num_colors"]
    for exams in student_schedule(res["coloring"], enr, tt).values():
        slots = [e["slot"] for e in exams]
        assert len(slots) == len(set(slots))


def test_timetable_skips_weekends():
    from datetime import date
    tt = build_timetable({"A": 0, "B": 1, "C": 2}, {"s": ["A", "B", "C"]},
                         start_date=date(2026, 12, 25), sessions=["AM"])
    # 25 Dec 2026 is a Friday -> next exam is on Monday 28 Dec
    assert [t["date"] for t in tt] == ["2026-12-25", "2026-12-28", "2026-12-29"]
