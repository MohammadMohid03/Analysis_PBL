# Report Notes: Exam Timetable Generator (Merge Sort + Greedy + BFS)

These notes follow the PBL brief section by section and can be adapted into the final report.

---

## 1. Problem definition

**Problem.** A university must schedule final exams. If a student is enrolled in two courses,
those two exams cannot be held in the same slot. We want a clash-free timetable that uses as
**few exam slots as possible**, so the exam period is short.

**Objectives**
1. Find every pair of clashing courses from enrollment data.
2. Give each course an exam slot so that no student has two exams at once.
3. Keep the number of slots small.
4. Check quickly whether the whole exam period fits in only 2 slots.

**Input.** A list of students and the courses each one takes (text or CSV), the first exam
date, the sessions per day, and whether weekends are skipped.

**Output.** The number of slots, the slot, date and session of each course, the colored
clash graph, each student's personal exam schedule, and a step trace.

**Assumptions**
- Every exam has the same duration and fits in one session.
- Rooms have unlimited capacity, so any number of exams can run in parallel.
- A student may have two exams on the same day, just not in the same session.
- Course codes are unique.

## 2. Modelling the problem as a graph

- **Vertex** = a course.
- **Edge** between two courses = at least one student takes both (they clash).
- **Slot** = a "color" given to a vertex. Two vertices joined by an edge must get different slots.

The graph is stored as an **adjacency list** (`course → set of clashing courses`).

## 3. Algorithm selection and justification

| Algorithm (course topic) | What it does here | Why it suits the problem |
|---|---|---|
| **Merge Sort** (divide and conquer) | Sorts courses by number of clashes, most first | The most-constrained courses are placed first while many slots are still free. Merge Sort is O(n log n) in every case and **stable**, so ties keep a fixed order. |
| **Greedy** | Gives each course the lowest slot not used by its already-scheduled neighbours | Each decision is locally best and never undone, which makes it fast (linear in graph size). It never uses more than (max clashes + 1) slots. |
| **BFS** (graph traversal) | Gives alternating slots level by level and checks whether 2 slots are enough | A graph needs only 2 slots exactly when it has no odd cycle. BFS finds that in O(V + E), and when the answer is yes, that 2-slot timetable is the best possible. |

**Why not just greedy?** Greedy is fast but not always optimal. On the crown graph test it
uses 4 slots, while BFS proves 2 are enough. Running BFS as well catches this case.

**Why not BFS alone?** BFS can only produce 2-slot timetables. Most real data has a group of
3 courses that all clash with each other (a triangle), so 3 or more slots are needed and
greedy is required.

## 4. Pseudocode

### 4.1 Build the clash graph
```
BUILD-GRAPH(enrollments)
  G ← empty adjacency list
  for each student s
      for each pair (a, b) of courses taken by s
          add b to G[a] and a to G[b]
  return G
```

### 4.2 Merge Sort
```
MERGE-SORT(A)
  if |A| ≤ 1 return A
  mid ← |A| / 2
  L ← MERGE-SORT(A[0 .. mid−1])
  R ← MERGE-SORT(A[mid .. n−1])
  return MERGE(L, R)

MERGE(L, R)
  i ← 0, j ← 0, result ← []
  while i < |L| and j < |R|
      if key(L[i]) ≤ key(R[j])  append L[i], i ← i + 1
      else                      append R[j], j ← j + 1
  append the rest of L and R
  return result
```
key(course) = (−degree, name): most clashes first, ties in alphabetical order.

### 4.3 Greedy slot assignment
```
GREEDY-SCHEDULE(G)
  order ← MERGE-SORT(courses of G)
  for each course v in order
      used ← { slot[u] : u ∈ G[v] and u already has a slot }
      c ← 0
      while c ∈ used:  c ← c + 1
      slot[v] ← c
  return slot
```

### 4.4 BFS 2-slot check
```
BFS-TWO-SLOTS(G)
  for each course s not yet visited          // covers every connected component
      slot[s] ← 0 ;  ENQUEUE(Q, s)
      while Q not empty
          v ← DEQUEUE(Q)
          for each u ∈ G[v]
              if u not visited
                  slot[u] ← 1 − slot[v] ;  ENQUEUE(Q, u)
              else if slot[u] = slot[v]
                  return NOT POSSIBLE          // odd cycle
  return slot                                  // 2 slots are enough
```

### 4.5 Final decision
```
SCHEDULE(G)
  g ← GREEDY-SCHEDULE(G)
  b ← BFS-TWO-SLOTS(G)
  if b is possible and b uses fewer slots than g:  return b
  else:                                            return g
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

**Step 1: clash graph (6 courses, 8 clashes)**

| Course | Clashes with | Degree |
|---|---|---|
| CS101 | ENG101, MTH101, PHY101 | 3 |
| MTH101 | CS101, CS201, PHY101 | 3 |
| PHY101 | CS101, ENG101, MTH101 | 3 |
| ENG101 | CS101, ISL101, PHY101 | 3 |
| CS201 | ISL101, MTH101 | 2 |
| ISL101 | CS201, ENG101 | 2 |

**Step 2: Merge Sort** (input order: CS101, MTH101, PHY101, ENG101, CS201, ISL101)

```
split  [CS101, MTH101, PHY101]            [ENG101, CS201, ISL101]
split  [CS101] [MTH101, PHY101]           [ENG101] [CS201, ISL101]
merge  [MTH101]+[PHY101]   → [MTH101, PHY101]
merge  [CS101]+[MTH101, PHY101] → [CS101, MTH101, PHY101]
merge  [CS201]+[ISL101]    → [CS201, ISL101]
merge  [ENG101]+[CS201, ISL101] → [ENG101, CS201, ISL101]
merge  [CS101, MTH101, PHY101]+[ENG101, CS201, ISL101]
       → [CS101, ENG101, MTH101, PHY101, CS201, ISL101]
```
Sorted: CS101(3), ENG101(3), MTH101(3), PHY101(3), CS201(2), ISL101(2)

**Step 3: Greedy**

| Course | Slots used by scheduled neighbours | Slot given |
|---|---|---|
| CS101 | none | **1** |
| ENG101 | 1 (CS101) | **2** |
| MTH101 | 1 (CS101) | **2** |
| PHY101 | 1 (CS101), 2 (ENG101, MTH101) | **3** |
| CS201 | 2 (MTH101) | **1** |
| ISL101 | 1 (CS201), 2 (ENG101) | **3** |

Greedy result: Slot 1 = {CS101, CS201}, Slot 2 = {ENG101, MTH101}, Slot 3 = {PHY101, ISL101}. **3 slots.**

**Step 4: BFS 2-slot check**

| Queue (front first) | Action |
|---|---|
| [CS101] | start: CS101 → Slot 1 |
| [ENG101, MTH101, PHY101] | dequeue CS101; neighbours ENG101, MTH101, PHY101 → Slot 2 |
| [MTH101, PHY101, ISL101] | dequeue ENG101; CS101 is fine (Slot 1); ISL101 → Slot 1; **PHY101 is already Slot 2, the same as ENG101 → CLASH** |

ENG101, PHY101 and CS101 form a triangle (an odd cycle), so **2 slots are impossible**.

**Step 5: final decision.** BFS failed, so the greedy timetable with **3 slots** is used.
Ali takes CS101, MTH101 and PHY101, which all clash with each other, so 3 slots is also the
minimum. The greedy answer is optimal here.

## 6. Testing (four inputs)

| # | Input | V | E | Greedy | BFS 2-slot | Final | Observation |
|---|---|---|---|---|---|---|---|
| 1 | Small dry run | 6 | 8 | 3 | No (ENG101–PHY101 odd cycle) | 3 | Matches the hand dry run; optimal |
| 2 | Medium university (45 students) | 16 | 58 | 7 | No | 7 | Realistic data. 7 was confirmed as the minimum with an exhaustive search during development |
| 3 | Crown graph | 8 | 12 | **4** | **Yes** | **2** | Greedy is not optimal here; BFS finds the 2-slot timetable |
| 4 | Dense K₆ | 6 | 15 | 6 | No | 6 | Every pair clashes, so each course needs its own slot |

**How correctness is checked**
- `is_valid_coloring` checks every clash edge after every run. The UI shows a "Clash-free" column.
- The Student view lists each student's exam slots, which are always distinct.
- `tests/test_coloring.py` has **74 automated tests**:
  - Merge Sort matches Python's built-in sort on 20 random lists, is stable, and handles empty, single-item, duplicate and reversed input.
  - Greedy is valid on all datasets, never uses more than Δ+1 slots, and never beats the brute-force minimum (it can't, because brute force is the true minimum).
  - BFS agrees with brute force on 20 random graphs about whether 2 slots are enough, and handles several components and isolated courses.
  - The final decision picks BFS on the crown graph and greedy otherwise.
  - Timetable dates skip weekends.

## 7. Complexity analysis (based on the implementation)

Notation: V = number of courses, E = number of clashing pairs, S = number of students,
k = maximum courses per student, Δ = maximum number of clashes of one course.

### 7.1 Building the graph (`build_conflict_graph`)
- A student with kₛ courses creates kₛ(kₛ−1)/2 pairs, and each set insertion is O(1) on average.
- Time **O(S·k²)**. Since k is about 5 in practice, this is effectively linear in S.
- Space **O(V + E)** for the adjacency list.

### 7.2 Merge Sort (`merge_sort`)
- Recurrence: T(n) = 2T(n/2) + cn. Each of the log₂ n levels of recursion merges n items in total.
- Time **O(V log V)** in the best, average and worst case. Each comparison of keys is O(1) because
  the degree is the size of a set.
- Space **O(V)** for the temporary lists, plus O(log V) recursion depth.

### 7.3 Greedy (`greedy_coloring`)

| Line | Cost |
|---|---|
| `order = merge_sort(...)` | O(V log V) |
| `for v in order` | V iterations |
| `for u in graph[v]` | deg(v); over all v, Σ deg(v) = 2E, so O(E) |
| `while c in used` | at most deg(v) + 1 steps, so O(V + E) in total |
| **Total** | **O(V log V + E)** |

Space **O(V)** for the order and slot map, plus O(Δ) for the `used` set.
**Upper bound on slots:** a course has at most Δ neighbours, so at most Δ slots are blocked,
and greedy never needs more than **Δ + 1** slots.

### 7.4 BFS 2-slot check (`bfs_two_coloring`)
- Each course is enqueued and dequeued once: O(V).
- Each adjacency list is scanned once, and each edge is seen twice: O(E).
- Time **O(V + E)**, space **O(V)** for the queue and slot map.
- (The code visits neighbours in sorted order only so the step trace is the same on every run.
  This adds O(E log Δ). Without the sort, BFS is exactly O(V + E).)

### 7.5 Overall
**Time O(S·k² + V log V + E)** and **space O(V + E)**. This is polynomial, so it scales to thousands of courses.

### 7.6 Empirical results (`python benchmark.py`)

Random data: V courses, 2V students, 4 courses each. BFS is run on a path of V courses so
that it always visits every course.

| V | E | Merge Sort ms | comparisons | Greedy slots | Greedy ms | BFS ms |
|---|---|---|---|---|---|---|
| 100 | 1063 | 0.30 | 542 | 11 | 1.12 | 0.12 |
| 200 | 2250 | 0.64 | 1290 | 11 | 2.55 | 0.32 |
| 400 | 4661 | 1.59 | 2962 | 12 | 5.02 | 0.40 |
| 800 | 9462 | 5.67 | 6691 | 12 | 15.55 | 0.82 |
| 1600 | 19049 | 11.41 | 14994 | 12 | 24.88 | 1.51 |
| 3200 | 38252 | 19.82 | 33250 | 12 | 66.59 | 3.59 |

Observations:
- **Merge Sort comparisons** grow slightly faster than V: 542 → 33,250 while V grows 32×.
  The ratio comparisons / (V log₂ V) stays between 0.8 and 0.9, which matches **O(V log V)**.
- **Greedy time** roughly doubles whenever V and E double, which matches **O(V log V + E)**.
- **BFS time** roughly doubles whenever V doubles, which matches **O(V + E)**.
- The slot count stays around 11 to 12, close to the theoretical guarantee of at most Δ + 1.

Timings depend on the machine, so run `python benchmark.py` again on your own machine for the final report.

## 8. Conclusion

Exam scheduling maps naturally onto a clash graph. Merge Sort puts the most-constrained
courses first, and greedy then builds a clash-free timetable in O(V log V + E) time. Greedy is
fast but not always optimal. The crown-graph test shows it using 4 slots where 2 are
enough, and an O(V + E) BFS check catches this case. Together, the three course algorithms
give valid timetables quickly, and give provably optimal ones whenever 2 slots are enough.

## 9. References

1. T. H. Cormen, C. E. Leiserson, R. L. Rivest, C. Stein, *Introduction to Algorithms*, 4th ed., MIT Press, 2022. (Merge Sort ch. 2; BFS ch. 20; greedy algorithms ch. 15.)
2. D. J. A. Welsh and M. B. Powell, "An upper bound for the chromatic number of a graph and its application to timetabling problems," *The Computer Journal*, 10(1), 1967.
3. J. Kleinberg and É. Tardos, *Algorithm Design*, Pearson, 2005. (Bipartite testing with BFS, §3.4.)
