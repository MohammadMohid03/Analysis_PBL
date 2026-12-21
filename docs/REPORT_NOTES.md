# Report Notes: Exam Timetable Generator using Graph Coloring

These notes follow the PBL brief section by section and can be adapted into the final report.

---

## 1. Problem definition

**Problem.** A university must schedule final exams. If a student is enrolled in two courses,
those two exams cannot be held in the same slot. The goal is a clash-free timetable that uses
the **minimum number of exam slots**, so the exam period is as short as possible.

**Objectives**
1. Detect every pair of clashing courses from enrollment data.
2. Assign each course an exam slot so that no student has two exams at once.
3. Minimise the number of slots.
4. Compare a fast heuristic (Welsh-Powell), a smarter heuristic (DSatur) and an exact method (backtracking).

**Input.** A list of students and the courses each one takes (text or CSV), the first exam
date, the sessions per day, and whether weekends are skipped.

**Output.** The number of slots, the slot, date and session of each course, the colored
conflict graph, each student's personal exam schedule, and a step trace.

**Assumptions**
- Every exam has the same duration and fits in one session.
- Rooms have unlimited capacity, so any number of exams can run in parallel.
- A student may have two exams on the same day, just not in the same session.
- Course codes are unique strings.

## 2. Modelling as graph coloring

Build an undirected graph G = (V, E):
- V = set of courses
- (u, v) ∈ E if some student takes both u and v

A slot assignment is a function color: V → {1..k}. It is clash-free if
color(u) ≠ color(v) for every edge (u, v). The fewest slots possible is the **chromatic
number χ(G)**. Deciding whether χ(G) ≤ k is **NP-complete** for k ≥ 3 (Karp, 1972), so
no polynomial-time exact algorithm is known. That is why greedy heuristics are used on
large inputs and exact search only on small ones.

## 3. Algorithm selection and justification

| Criterion | Welsh-Powell | DSatur | Backtracking |
|---|---|---|---|
| Idea | Color high-degree courses first | Color the most constrained course next | Try all assignments, undo dead ends |
| Time | O(C·(V+E)) | O(V²) | Exponential |
| Optimal | No | No (exact for bipartite graphs) | Yes |
| Use | Very large inputs | Default choice | Small inputs (≤ 40 courses), and as a reference for checking the heuristics |

**Why graph coloring rather than BFS, MST or sorting?** The constraint "these two cannot
share a slot" is exactly an edge in a graph, and "fewest slots" is exactly the chromatic
number. No shortest-path or spanning-tree formulation captures it.

**Why DSatur as the main algorithm?** It is as simple as greedy coloring but picks the
vertex with the fewest remaining options. That avoids the bad orderings that trap
Welsh-Powell (see the crown graph test), and it is still polynomial.

## 4. Pseudocode

### 4.1 Build conflict graph
```
BUILD-GRAPH(enrollments)
  G ← empty adjacency map
  for each student s
      for each pair (a, b) of courses taken by s
          add edge a–b to G
  return G
```

### 4.2 Welsh-Powell
```
WELSH-POWELL(G)
  order ← vertices sorted by degree, descending (ties by name)
  color ← 0
  while some vertex is uncolored
      for each v in order
          if v uncolored and no neighbour of v has color
              col[v] ← color
      color ← color + 1
  return col
```

### 4.3 DSatur
```
DSATUR(G)
  for each v: sat[v] ← ∅                 // colors seen on v's neighbours
  U ← V                                   // uncolored vertices
  while U ≠ ∅
      v ← vertex in U with max |sat[v]|, ties by max degree, then name
      c ← smallest color not in sat[v]
      col[v] ← c ;  U ← U − {v}
      for each neighbour u of v in U
          sat[u] ← sat[u] ∪ {c}
  return col
```

### 4.4 Backtracking (exact)
```
EXACT-COLOR(G)
  upper ← DSATUR(G).numColors             // known valid answer
  lower ← size of a clique found greedily  // can never use fewer colors
  order ← vertices by degree, descending
  for k ← lower to upper − 1
      if TRY(0, k) return k
  return upper

TRY(i, k)
  if i = |V| return TRUE
  v ← order[i]
  for c ← 0 to min(k, maxUsed + 2) − 1     // symmetry breaking
      if no neighbour of v has color c
          col[v] ← c
          if TRY(i + 1, k) return TRUE
          remove col[v]                     // backtrack
  return FALSE
```

## 5. Dry run (dataset `1_small_dry_run.txt`)

| Student | Courses |
|---|---|
| Ali | CS101, MTH101, PHY101 |
| Sara | CS101, ENG101 |
| Usman | MTH101, CS201 |
| Ayesha | PHY101, ENG101 |
| Bilal | CS201, ISL101 |
| Hina | ENG101, ISL101 |

**Step 1: conflict graph (6 vertices, 8 edges)**

| Course | Neighbours | Degree |
|---|---|---|
| CS101 | ENG101, MTH101, PHY101 | 3 |
| ENG101 | CS101, ISL101, PHY101 | 3 |
| MTH101 | CS101, CS201, PHY101 | 3 |
| PHY101 | CS101, ENG101, MTH101 | 3 |
| CS201 | ISL101, MTH101 | 2 |
| ISL101 | CS201, ENG101 | 2 |

CS101, MTH101 and PHY101 form a triangle (Ali takes all three), so at least **3 slots** are needed.

**Step 2: Welsh-Powell**

Order: CS101(3), ENG101(3), MTH101(3), PHY101(3), CS201(2), ISL101(2)

| Pass | Vertex | Decision |
|---|---|---|
| Slot 1 | CS101 | assign Slot 1 |
| | ENG101 | skip (neighbour CS101 has Slot 1) |
| | MTH101 | skip (CS101) |
| | PHY101 | skip (CS101) |
| | CS201 | assign Slot 1 |
| | ISL101 | skip (CS201) |
| Slot 2 | ENG101 | assign Slot 2 |
| | MTH101 | assign Slot 2 |
| | PHY101 | skip (MTH101 has Slot 2) |
| | ISL101 | skip (ENG101 has Slot 2) |
| Slot 3 | PHY101 | assign Slot 3 |
| | ISL101 | assign Slot 3 |

Result: Slot 1 = {CS101, CS201}, Slot 2 = {ENG101, MTH101}, Slot 3 = {PHY101, ISL101}. **3 slots.**

**Step 3: DSatur**

| Step | Picked (sat, deg) | Reason | Slot |
|---|---|---|---|
| 1 | CS101 (0, 3) | all sat 0, highest degree, first by name | 1 |
| 2 | ENG101 (1, 3) | sat 1, degree 3, first by name | 2 |
| 3 | PHY101 (2, 3) | sees Slots 1 and 2 | 3 |
| 4 | MTH101 (2, 3) | sees Slots 1 and 3 | 2 |
| 5 | CS201 (1, 2) | ties with ISL101, first by name | 1 |
| 6 | ISL101 (2, 2) | sees Slots 1 and 2 | 3 |

Result: **3 slots**, the same as Welsh-Powell.

**Step 4: Backtracking.** DSatur gives an upper bound of 3. The greedy clique search finds
the triangle {CS101, MTH101, PHY101}, so the lower bound is 3. Since lower = upper, no search
is needed and **3 is proven optimal**.

## 6. Testing (four inputs)

| # | Input | V | E | Welsh-Powell | DSatur | Exact | Observation |
|---|---|---|---|---|---|---|---|
| 1 | Small dry run | 6 | 8 | 3 | 3 | 3 | All optimal; matches the hand dry run |
| 2 | Medium university (45 students) | 16 | 58 | 7 | 7 | 7 | Heuristics optimal on realistic data |
| 3 | Crown graph (bipartite) | 8 | 12 | **4** | 2 | 2 | Welsh-Powell uses twice the optimum; DSatur is exact on bipartite graphs |
| 4 | Dense K₆ | 6 | 15 | 6 | 6 | 6 | Every pair clashes, so each course needs its own slot |

**How correctness is checked**
- `is_valid_coloring` checks every edge after every run, and the UI shows a "Clash-free" column.
- The Student view lists each student's exam slots, which are always distinct.
- `tests/test_coloring.py` has 37 automated tests: parsing, graph construction, all four
  datasets, edge cases (empty graph, isolated vertices), 15 random graphs where the exact
  result is compared with brute force, and a check that the timetable skips weekends.

## 7. Complexity analysis (based on the implementation)

Notation: V = courses, E = clashing pairs, S = students, k = maximum courses per student,
Δ = maximum degree, C = colors used.

### 7.1 Building the graph (`build_conflict_graph`)
- Each student with kₛ courses produces kₛ(kₛ−1)/2 pairs, and each set insertion costs O(1) on average.
- Time: Σ kₛ² ≤ **O(S·k²)**. Since k is small in practice (5 to 6), this is about linear in S.
- Space: adjacency sets **O(V + E)**, plus the weight map O(E).

### 7.2 Welsh-Powell (`welsh_powell`)
| Step | Cost |
|---|---|
| Sort by degree | O(V log V) |
| Outer `while` loop | runs C times (C ≤ Δ + 1) |
| Inner `for v in order` | V iterations per pass |
| Neighbour check for each uncolored v | O(deg v), so O(E) per pass |
| **Total** | **O(V log V + C·(V + E))** |

Worst case: a complete graph, where C = V and E = V(V−1)/2, gives **O(V³)**.
Space: **O(V)** for the order and the color map.

### 7.3 DSatur (`dsatur`)
| Step | Cost |
|---|---|
| Main loop | V iterations |
| Find max-saturation vertex by linear scan | O(V) per iteration, so O(V²) in total |
| Find smallest free color | O(deg v + 1), so O(V + E) in total |
| Update neighbours' saturation sets | O(deg v), so O(E) in total |
| **Total** | **O(V² + E) = O(V²)** (since E < V²) |

Space: saturation sets hold at most one entry per edge end, so **O(V + E)**.
(Using a priority queue gives O((V + E) log V), which is better for sparse graphs.)

### 7.4 Backtracking (`backtracking`)
- The bound computation calls DSatur (O(V²)) and a greedy clique search (polynomial).
- The search tree has depth V, and each node tries up to k colors, so there are at most kⱽ leaves.
- Each node does an O(Δ) neighbour check and an O(V) max-used scan.
- Time: **O(kⱽ · V)**, which is exponential. It is repeated for each k between the lower and upper bounds (at most Δ + 1 times).
- Space: recursion depth V plus the color map, so **O(V)**.
- Symmetry breaking (never skipping a color index) and good bounds prune most of the tree,
  but the worst case is still exponential, which is consistent with graph coloring being NP-hard.

### 7.5 Empirical results (`python benchmark.py`, random data, 2V students × 4 courses)

| V | E | WP slots | WP ms | DSatur slots | DSatur ms | Exact slots | Exact ms |
|---|---|---|---|---|---|---|---|
| 10 | 43 | 8 | 0.09 | 8 | 0.04 | 8 | 0.27 |
| 20 | 128 | 9 | 0.22 | 9 | 0.10 | 9 | 0.93 |
| 25 | 194 | 9 | 0.18 | 9 | 0.15 | 9 | 11.15 |
| 100 | 1063 | 11 | 1.46 | 9 | 2.17 | – | – |
| 400 | 4661 | 12 | 4.02 | 10 | 18.11 | – | – |
| 800 | 9462 | 12 | 7.93 | 10 | 72.82 | – | – |

Observations:
- DSatur's time grows by about 4× each time V doubles (400 → 800: 18 → 73 ms), as expected for O(V²).
- Welsh-Powell is faster on large inputs but uses up to **20% more slots** (12 vs 10).
- The exact method's time jumps sharply once V passes about 25, as expected for exponential growth.

Timings depend on the machine, so run the benchmark again on your own machine for the final report.

## 8. Conclusion

Exam scheduling maps naturally onto graph coloring. The greedy algorithms produce valid
timetables in polynomial time. DSatur matched the optimum on every realistic test, while
Welsh-Powell can be fooled by an unlucky vertex order (crown graph). The exact backtracking
algorithm confirms optimality on small inputs, but its exponential growth makes it
impractical for large ones. DSatur gives the best balance of speed and quality.

## 9. References

1. D. J. A. Welsh and M. B. Powell, "An upper bound for the chromatic number of a graph and its application to timetabling problems," *The Computer Journal*, 10(1), 1967.
2. D. Brélaz, "New methods to color the vertices of a graph," *Communications of the ACM*, 22(4), 1979.
3. R. M. Karp, "Reducibility among combinatorial problems," *Complexity of Computer Computations*, 1972.
4. T. H. Cormen et al., *Introduction to Algorithms*, 4th ed., MIT Press, 2022.
