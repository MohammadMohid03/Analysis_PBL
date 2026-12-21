# Exam Timetable Generator using Graph Coloring

An Analysis of Algorithms PBL project. It schedules university exams so that **no student
has two exams at the same time**, while using **as few exam slots as possible**.

The problem is modelled as **graph coloring**:

| Real world | Graph |
|---|---|
| Course | Vertex |
| Two courses share at least one student | Edge (clash) |
| Exam slot (date + session) | Color |
| Clash-free timetable | Proper coloring (no edge has both ends the same color) |
| Fewest slots | Chromatic number χ(G) |

Three algorithms are implemented and compared:

| Algorithm | Type | Time complexity | Optimal? |
|---|---|---|---|
| Welsh-Powell | Greedy, largest degree first | O(C·(V + E)), O(V³) worst | No (heuristic) |
| DSatur | Greedy, highest saturation first | O(V² + E) = O(V²) | No, but exact on bipartite graphs |
| Backtracking | Exhaustive search with pruning | O(kⱽ · V), exponential | Yes |

## Features

- Load a sample dataset, paste enrollments, or upload a `.txt` / `.csv` file
- Colored, interactive **conflict graph** (edge label = number of shared students)
- Dated **timetable** with configurable sessions per day and weekend skipping
- **Student view** that lists each student's exams to show there are no clashes
- **Step trace** of every algorithm, which can be used for the dry run
- **Comparison table** with slots used, time (ms), basic operation count and validity

## How to run

Requires Python 3.9 or newer.

```bash
git clone https://github.com/MohammadMohid03/Analysis_PBL.git
cd Analysis_PBL
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in a browser.

> The graph view loads the vis-network library from a CDN, so an internet connection is needed for the graph drawing. Everything else works offline.

### Run the tests

```bash
python -m pytest -v
```

### Run the benchmark (empirical complexity)

```bash
python benchmark.py
```

This prints a timing table and writes `benchmark_results.csv`.

## Input format

Text, one student per line:

```
Ali: CS101, MTH101, PHY101
Sara: CS101, ENG101
```

Or CSV with `student,course` rows (a header row is optional):

```
student,course
Ali,CS101
Ali,MTH101
```

## Sample datasets (test inputs)

| File | Purpose | Courses | Clashes | Result |
|---|---|---|---|---|
| `1_small_dry_run.txt` | Hand dry run | 6 | 8 | 3 slots with every algorithm (graph contains a triangle) |
| `2_medium_university.txt` | Realistic 45 students, 3 years | 16 | 58 | 7 slots with every algorithm |
| `3_crown_worst_case.txt` | Worst case for greedy | 8 | 12 | Welsh-Powell 4, DSatur 2, optimum 2 |
| `4_dense_complete.txt` | Every pair clashes (K₆) | 6 | 15 | 6 slots with every algorithm |

## Project structure

```
app.py                     Flask server and JSON API
benchmark.py               Timing experiment on random inputs
timetable/
  graph_builder.py         Parse enrollments, build the conflict graph
  coloring.py              Welsh-Powell, DSatur, backtracking, validity check
  scheduler.py             Map colors to dates and sessions, per-student view
static/                    Web interface (HTML, CSS, JavaScript)
datasets/                  Sample inputs
tests/                     pytest unit tests
docs/REPORT_NOTES.md       Pseudocode, dry run and complexity analysis for the report
```
