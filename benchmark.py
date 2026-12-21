"""Empirical running-time comparison for the complexity-analysis section.

Generates random enrollment data of growing size and times each algorithm.
Usage:  python benchmark.py            (prints a table and writes benchmark_results.csv)
"""

import csv
import random
import time

from timetable.coloring import SearchLimitExceeded, backtracking, dsatur, welsh_powell
from timetable.graph_builder import build_conflict_graph, edge_count


def random_enrollments(num_courses, num_students, courses_per_student=4, seed=0):
    rng = random.Random(seed)
    courses = [f"C{i:03d}" for i in range(num_courses)]
    return {f"S{s:04d}": rng.sample(courses, min(courses_per_student, num_courses))
            for s in range(num_students)}


def timed(fn, graph):
    start = time.perf_counter()
    res = fn(graph)
    return res, (time.perf_counter() - start) * 1000


def main():
    rows = []
    print(f"{'V':>5} {'E':>6} | {'WP slots':>8} {'WP ms':>8} {'WP ops':>9} | "
          f"{'DS slots':>8} {'DS ms':>8} {'DS ops':>9} | {'BT slots':>8} {'BT ms':>9}")
    for v in [10, 15, 20, 25, 50, 100, 200, 400, 800]:
        enr = random_enrollments(v, students := v * 2, seed=v)
        graph, _ = build_conflict_graph(enr)
        wp, wp_ms = timed(welsh_powell, graph)
        ds, ds_ms = timed(dsatur, graph)
        bt_slots, bt_ms = "-", "-"
        if v <= 25:
            try:
                bt, t = timed(lambda g: backtracking(g, max_steps=5_000_000), graph)
                bt_slots, bt_ms = bt["num_colors"], f"{t:.2f}"
            except SearchLimitExceeded:
                bt_slots, bt_ms = "limit", "-"
        e = edge_count(graph)
        print(f"{v:>5} {e:>6} | {wp['num_colors']:>8} {wp_ms:>8.2f} {wp['operations']:>9} | "
              f"{ds['num_colors']:>8} {ds_ms:>8.2f} {ds['operations']:>9} | {bt_slots:>8} {bt_ms:>9}")
        rows.append([v, e, students, wp["num_colors"], round(wp_ms, 3), wp["operations"],
                     ds["num_colors"], round(ds_ms, 3), ds["operations"], bt_slots, bt_ms])

    with open("benchmark_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["courses_V", "clashes_E", "students", "wp_slots", "wp_ms", "wp_ops",
                    "dsatur_slots", "dsatur_ms", "dsatur_ops", "backtrack_slots", "backtrack_ms"])
        w.writerows(rows)
    print("\nSaved benchmark_results.csv")


if __name__ == "__main__":
    main()
