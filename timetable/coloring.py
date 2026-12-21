"""Graph coloring algorithms for exam scheduling.

Every algorithm takes  graph = {vertex: set(neighbours)}  and returns a dict:

    {
        "algorithm":  name,
        "coloring":   {vertex: color_index (0-based)},
        "num_colors": number of distinct colors (= exam slots),
        "operations": count of basic steps (for empirical analysis),
        "trace":      list of human-readable steps (for the dry run),
        "optimal":    True / False / None (None = unknown),
    }

Colors are 0-based integers; color i means "exam slot i + 1".
Ties are always broken by vertex name so results are deterministic.
"""

import time

TRACE_LIMIT = 300  # do not store more trace lines than this


def _add_trace(trace, msg):
    if len(trace) < TRACE_LIMIT:
        trace.append(msg)
    elif len(trace) == TRACE_LIMIT:
        trace.append("... (trace truncated)")


def _slot(c):
    return f"Slot {c + 1}"


# ---------------------------------------------------------------------------
# 1. Welsh-Powell (greedy, largest degree first)
# ---------------------------------------------------------------------------
def welsh_powell(graph):
    """Welsh-Powell greedy coloring.

    Pseudocode:
        sort vertices by degree (descending)
        color = 0
        while some vertex is uncolored:
            for v in sorted order:
                if v uncolored and no neighbour of v has `color`:
                    assign color to v
            color = color + 1

    Time : O(V log V) for sorting
           + C passes, each scanning V vertices and the edges of the still
             uncolored ones -> O(C * (V + E)),  C = colors used <= max_degree + 1
           Worst case (complete graph, C = V, E ~ V^2/2) -> O(V^3)
    Space: O(V) for the order and the coloring
    """
    order = sorted(graph, key=lambda v: (-len(graph[v]), v))
    coloring = {}
    trace = []
    ops = 0
    _add_trace(trace, "Order by degree: " + ", ".join(f"{v}({len(graph[v])})" for v in order))

    color = 0
    while len(coloring) < len(order):
        members = []  # vertices already given `color` in this pass
        for v in order:
            ops += 1
            if v in coloring:
                continue
            # v can take `color` only if no neighbour already has it
            clash = None
            for u in graph[v]:
                ops += 1
                if coloring.get(u) == color:
                    clash = u
                    break
            if clash is None:
                coloring[v] = color
                members.append(v)
                _add_trace(trace, f"{v} -> {_slot(color)}")
            else:
                _add_trace(trace, f"{v} skipped for {_slot(color)} (conflicts with {clash})")
        _add_trace(trace, f"{_slot(color)} done: {', '.join(members)}")
        color += 1

    return _result("Welsh-Powell", coloring, ops, trace)


# ---------------------------------------------------------------------------
# 2. DSatur (greedy, highest saturation first)
# ---------------------------------------------------------------------------
def dsatur(graph):
    """DSatur (Degree of SATURation) coloring by Brelaz (1979).

    saturation(v) = number of DIFFERENT colors among v's colored neighbours.

    Pseudocode:
        while some vertex is uncolored:
            pick uncolored v with max saturation (tie: max degree, then name)
            give v the smallest color not used by its neighbours
            update saturation of v's uncolored neighbours

    Time : O(V^2 + E) with the simple linear scan used here
           (V picks, each scanning up to V vertices; every edge examined
           a constant number of times when updating saturation)
    Space: O(V + E) for the neighbour-color sets
    """
    coloring = {}
    neighbour_colors = {v: set() for v in graph}  # colors seen around v
    uncolored = set(graph)
    trace = []
    ops = 0

    while uncolored:
        # select vertex: max saturation, then max degree, then smallest name
        best = None
        best_key = None
        for v in uncolored:
            ops += 1
            key = (len(neighbour_colors[v]), len(graph[v]))
            if best is None or key > best_key or (key == best_key and v < best):
                best, best_key = v, key
        # smallest color not in use by neighbours
        c = 0
        while c in neighbour_colors[best]:
            ops += 1
            c += 1
        coloring[best] = c
        uncolored.remove(best)
        _add_trace(trace, f"{best} (sat={best_key[0]}, deg={best_key[1]}) -> {_slot(c)}")
        for u in graph[best]:
            ops += 1
            if u in uncolored:
                neighbour_colors[u].add(c)

    return _result("DSatur", coloring, ops, trace)


# ---------------------------------------------------------------------------
# 3. Backtracking (exact minimum)
# ---------------------------------------------------------------------------
class SearchLimitExceeded(Exception):
    pass


def backtracking(graph, max_steps=2_000_000):
    """Exact chromatic number by backtracking.

    Try k = lower_bound, lower_bound + 1, ... and for each k search for a
    valid k-coloring by assigning colors to vertices one at a time
    (highest degree first) and undoing a choice when it leads to a dead end.

    Pseudocode:
        upper = DSatur(G).num_colors           # a known valid answer
        for k = lower_bound .. upper - 1:
            if try_color(0, k): return k        # found smaller coloring
        return upper

        try_color(i, k):
            if i == V: return True
            for c in 0 .. k-1:
                if no neighbour of order[i] has color c:
                    color[order[i]] = c
                    if try_color(i + 1, k): return True
                    uncolor order[i]                 # backtrack
            return False

    Time : O(k^V * V) in the worst case -> exponential (graph coloring is NP-hard)
    Space: O(V) recursion depth + O(V) for the coloring

    Raises SearchLimitExceeded if more than `max_steps` assignments are tried.
    """
    if not graph:
        return _result("Backtracking (exact)", {}, 0, [], optimal=True)

    upper_result = dsatur(graph)
    upper = upper_result["num_colors"]
    order = sorted(graph, key=lambda v: (-len(graph[v]), v))
    trace = [f"DSatur gives an upper bound of {upper} slots"]
    lower = _greedy_clique_size(graph)
    _add_trace(trace, f"Lower bound (size of a clique found greedily): {lower}")

    state = {"ops": upper_result["operations"]}  # include the DSatur bound
    best_coloring = upper_result["coloring"]

    def try_color(i, k, coloring):
        if i == len(order):
            return True
        v = order[i]
        # symmetry breaking: never use a color more than one higher than
        # the highest color used so far
        max_used = max(coloring.values(), default=-1)
        for c in range(min(k, max_used + 2)):
            state["ops"] += 1
            if state["ops"] > max_steps:
                raise SearchLimitExceeded()
            if all(coloring.get(u) != c for u in graph[v]):
                coloring[v] = c
                if try_color(i + 1, k, coloring):
                    return True
                del coloring[v]  # backtrack
        return False

    for k in range(lower, upper):
        coloring = {}
        _add_trace(trace, f"Trying k = {k} ...")
        if try_color(0, k, coloring):
            best_coloring = dict(coloring)
            _add_trace(trace, f"Found a valid coloring with {k} slots")
            break
        _add_trace(trace, f"No valid coloring with {k} slots")
    else:
        _add_trace(trace, f"Upper bound {upper} is optimal")

    return _result("Backtracking (exact)", best_coloring, state["ops"], trace, optimal=True)


def _greedy_clique_size(graph):
    """Size of a clique found greedily: a cheap lower bound on colors needed."""
    best = 1 if graph else 0
    for start in graph:
        clique = [start]
        candidates = set(graph[start])
        while candidates:
            v = max(candidates, key=lambda x: (len(graph[x] & candidates), x))
            clique.append(v)
            candidates &= graph[v]
        best = max(best, len(clique))
    return best


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _result(name, coloring, ops, trace, optimal=None):
    return {
        "algorithm": name,
        "coloring": coloring,
        "num_colors": (max(coloring.values()) + 1) if coloring else 0,
        "operations": ops,
        "trace": trace,
        "optimal": optimal,
    }


def is_valid_coloring(graph, coloring):
    """True if every vertex is colored and no edge joins two same colors."""
    if set(coloring) != set(graph):
        return False
    return all(coloring[v] != coloring[u] for v in graph for u in graph[v])


ALGORITHMS = {
    "welsh_powell": welsh_powell,
    "dsatur": dsatur,
    "backtracking": backtracking,
}

BACKTRACK_MAX_VERTICES = 40


def run_algorithm(name, graph):
    """Run one algorithm, adding elapsed time in milliseconds."""
    fn = ALGORITHMS[name]
    start = time.perf_counter()
    result = fn(graph)
    result["time_ms"] = round((time.perf_counter() - start) * 1000, 3)
    result["valid"] = is_valid_coloring(graph, result["coloring"])
    return result
