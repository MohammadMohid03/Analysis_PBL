"""Exam-slot assignment with algorithms from the course.

1. merge_sort         - sort courses by number of clashes (divide and conquer)
2. greedy_coloring    - give each course the first slot its neighbours do not use
3. bfs_two_coloring   - BFS check: can ALL exams fit in just 2 slots? (bipartite test)
4. schedule           - run both; if BFS proves 2 slots work use that, otherwise greedy

The graph is an adjacency list:  graph = {course: set(clashing courses)}
Slot numbers are 0-based internally (color 0 = "Slot 1").
"""

import time
from collections import deque

TRACE_LIMIT = 300  # stop storing trace lines after this many
STEP_LIMIT = 2000  # structured steps kept for the UI step player


def _add_trace(trace, msg):
    if len(trace) < TRACE_LIMIT:
        trace.append(msg)
    elif len(trace) == TRACE_LIMIT:
        trace.append("... (trace truncated)")


def _slot(c):
    return f"Slot {c + 1}"


# ---------------------------------------------------------------------------
# 1. Merge Sort
# ---------------------------------------------------------------------------
def merge_sort(items, key, counter=None, trace=None, depth=0):
    """Stable merge sort of `items` by `key(item)` (ascending).

    MERGE-SORT(A):
        if length(A) <= 1: return A
        mid   = length(A) / 2
        left  = MERGE-SORT(A[0 .. mid-1])
        right = MERGE-SORT(A[mid .. n-1])
        return MERGE(left, right)

    Time : T(n) = 2T(n/2) + O(n)  ->  O(n log n)   (best, average and worst)
    Space: O(n) for the temporary lists in MERGE

    `counter` (a dict) counts comparisons; `trace` records merge steps.
    """
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key, counter, trace, depth + 1)
    right = merge_sort(items[mid:], key, counter, trace, depth + 1)
    merged = _merge(left, right, key, counter)
    if trace is not None:
        _add_trace(trace, f"{'  ' * depth}merge {left} + {right} -> {merged}")
    return merged


def _merge(left, right, key, counter):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if counter is not None:
            counter["ops"] += 1
        if key(left[i]) <= key(right[j]):  # '<=' keeps the sort stable
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


# ---------------------------------------------------------------------------
# 2. Greedy coloring (courses ordered by Merge Sort)
# ---------------------------------------------------------------------------
def greedy_coloring(graph):
    """Largest-degree-first greedy slot assignment.

    GREEDY-SCHEDULE(G):
        order = MERGE-SORT(courses, by degree descending, then name)
        for each course v in order:
            used = { slot[u] : u is a neighbour of v and u already has a slot }
            slot[v] = smallest slot number not in used
        return slot

    Time : O(V log V)  merge sort
         + O(V + E)    each course looks at its neighbours once (sum of degrees = 2E)
         = O(V log V + E)
    Space: O(V) for order and slots (+ O(deg) for the `used` set)
    """
    counter = {"ops": 0}
    trace = []
    courses = list(graph)
    # sort key: higher degree first, ties broken alphabetically
    order = merge_sort(courses, key=lambda v: (-len(graph[v]), v), counter=counter, trace=trace)
    _add_trace(trace, "Sorted order (degree): " + ", ".join(f"{v}({len(graph[v])})" for v in order))

    slot = {}
    steps = []  # structured steps for the UI's step-by-step player
    for v in order:
        used = set()
        for u in graph[v]:
            counter["ops"] += 1
            if u in slot:
                used.add(slot[u])
        c = 0
        while c in used:
            counter["ops"] += 1
            c += 1
        slot[v] = c
        busy = ", ".join(_slot(x) for x in sorted(used)) or "none"
        _add_trace(trace, f"{v}: neighbours use [{busy}] -> {_slot(c)}")
        if len(steps) < STEP_LIMIT:
            steps.append({"type": "assign", "course": v, "used": sorted(used), "slot": c})

    res = _result("Merge Sort + Greedy", slot, counter["ops"], trace)
    res.update(order=order, steps=steps)
    return res


# ---------------------------------------------------------------------------
# 3. BFS two-slot check (bipartite test)
# ---------------------------------------------------------------------------
def bfs_two_coloring(graph):
    """Use BFS to decide whether all exams fit into just 2 slots.

    BFS-TWO-SLOTS(G):
        for each course s not yet visited:          # handles every component
            slot[s] = 0 ; Q = [s]
            while Q not empty:
                v = DEQUEUE(Q)
                for each neighbour u of v:
                    if u not visited:
                        slot[u] = 1 - slot[v] ; ENQUEUE(Q, u)
                    else if slot[u] == slot[v]:
                        return "NOT possible"       # odd cycle found
        return slot                                 # 2 slots are enough

    Time : O(V + E)  every course is enqueued once, every edge checked twice
    Space: O(V) for the queue and slot map
    """
    slot = {}
    trace = []
    steps = []
    ops = 0
    components = 0

    def step(item):
        if len(steps) < STEP_LIMIT:
            steps.append(item)
    for start in sorted(graph):
        if start in slot:
            continue
        components += 1
        slot[start] = 0
        queue = deque([start])
        _add_trace(trace, f"Component {components}: start BFS at {start} -> {_slot(0)}")
        step({"type": "start", "course": start, "slot": 0})
        while queue:
            v = queue.popleft()
            for u in sorted(graph[v]):
                ops += 1
                if u not in slot:
                    slot[u] = 1 - slot[v]
                    queue.append(u)
                    _add_trace(trace, f"visit {u} from {v} -> {_slot(slot[u])}")
                    step({"type": "visit", "course": u, "from": v, "slot": slot[u]})
                elif slot[u] == slot[v]:
                    _add_trace(trace, f"CLASH: {v} and {u} both need {_slot(slot[v])} "
                                      f"-> odd cycle, 2 slots are NOT enough")
                    step({"type": "clash", "a": v, "b": u, "slot": slot[v]})
                    res = _result("BFS 2-slot check", {}, ops, trace)
                    res.update(bipartite=False, conflict=[v, u], components=components,
                               steps=steps, partial=dict(slot))
                    return res
    _add_trace(trace, f"No clash found in {components} component(s): 2 slots are enough")
    res = _result("BFS 2-slot check", slot, ops, trace)
    res.update(bipartite=True, conflict=None, components=components, steps=steps)
    return res


# ---------------------------------------------------------------------------
# 4. Final schedule: compare both, pick the better
# ---------------------------------------------------------------------------
def schedule(graph):
    """Run both algorithms and choose the final timetable.

    If BFS proves 2 slots are enough, that answer is optimal (any graph with
    an edge needs at least 2 slots), so it is used unless greedy is just as
    good. Otherwise the greedy result is used.
    """
    greedy = timed(greedy_coloring, graph)
    bfs = timed(bfs_two_coloring, graph)
    if bfs["bipartite"] and bfs["num_colors"] < greedy["num_colors"]:
        chosen = "bfs"
    else:
        chosen = "greedy"
    return {"greedy": greedy, "bfs": bfs, "chosen": chosen}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _result(name, coloring, ops, trace):
    return {
        "algorithm": name,
        "coloring": coloring,
        "num_colors": (max(coloring.values()) + 1) if coloring else 0,
        "operations": ops,
        "trace": trace,
    }


def timed(fn, graph):
    start = time.perf_counter()
    result = fn(graph)
    result["time_ms"] = round((time.perf_counter() - start) * 1000, 3)
    result["valid"] = is_valid_coloring(graph, result["coloring"])
    return result


def is_valid_coloring(graph, coloring):
    """True if every course has a slot and no clashing pair shares a slot."""
    if set(coloring) != set(graph):
        return False
    return all(coloring[v] != coloring[u] for v in graph for u in graph[v])
