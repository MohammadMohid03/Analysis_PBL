"""Empirical running-time measurements for the complexity-analysis section.

Generates random enrollment data of growing size and times:
  * Merge Sort alone (on the course list)
  * Merge Sort + Greedy slot assignment
  * BFS 2-slot check (run on a tree-shaped graph so BFS always visits everything)

Usage:  python benchmark.py   (prints a table and writes benchmark_results.csv)
"""

import csv
import random
import time

from timetable.coloring import bfs_two_coloring, greedy_coloring, merge_sort
from timetable.graph_builder import build_conflict_graph, edge_count


def random_enrollments(num_courses, num_students, courses_per_student=4, seed=0):
    rng = random.Random(seed)
    courses = [f"C{i:05d}" for i in range(num_courses)]
    return {f"S{s:05d}": rng.sample(courses, min(courses_per_student, num_courses))
            for s in range(num_students)}


def chain_graph(n):
    """A path C0 - C1 - ... - Cn-1 : bipartite, so BFS runs to completion."""
    names = [f"C{i:05d}" for i in range(n)]
    g = {v: set() for v in names}
    for a, b in zip(names, names[1:]):
        g[a].add(b)
        g[b].add(a)
    return g


def ms(fn, *args):
    start = time.perf_counter()
    out = fn(*args)
    return out, (time.perf_counter() - start) * 1000


def main():
    rows = []
    header = (f"{'V':>6} {'E':>7} | {'sort ms':>8} {'sort cmp':>9} | "
              f"{'greedy slots':>12} {'greedy ms':>9} {'greedy ops':>10} | {'BFS ms':>7} {'BFS ops':>8}")
    print(header)
    print("-" * len(header))
    for v in [100, 200, 400, 800, 1600, 3200]:
        enr = random_enrollments(v, v * 2, seed=v)
        graph, _ = build_conflict_graph(enr)
        e = edge_count(graph)

        counter = {"ops": 0}
        _, sort_ms = ms(lambda: merge_sort(list(graph), key=lambda x: (-len(graph[x]), x), counter=counter))
        greedy, greedy_ms = ms(greedy_coloring, graph)
        bfs, bfs_ms = ms(bfs_two_coloring, chain_graph(v))

        print(f"{v:>6} {e:>7} | {sort_ms:>8.2f} {counter['ops']:>9} | "
              f"{greedy['num_colors']:>12} {greedy_ms:>9.2f} {greedy['operations']:>10} | "
              f"{bfs_ms:>7.2f} {bfs['operations']:>8}")
        rows.append([v, e, round(sort_ms, 3), counter["ops"], greedy["num_colors"],
                     round(greedy_ms, 3), greedy["operations"], round(bfs_ms, 3), bfs["operations"]])

    with open("benchmark_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["courses_V", "clashes_E", "mergesort_ms", "mergesort_comparisons",
                    "greedy_slots", "greedy_ms", "greedy_ops", "bfs_ms", "bfs_ops"])
        w.writerows(rows)
    print("\nSaved benchmark_results.csv")


if __name__ == "__main__":
    main()
