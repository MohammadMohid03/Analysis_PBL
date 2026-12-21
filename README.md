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

It uses three algorithms from the course:

| Algorithm | Role | Time complexity |
|---|---|---|
| **Merge Sort** | Sort courses by number of clashes (most first) | O(V log V) |
| **Greedy** | Give each course, in that order, the first slot no clashing course uses | O(V + E) |
| **BFS** | Check whether all exams fit in just 2 slots (bipartite test) | O(V + E) |

Overall: **O(V log V + E)** time and **O(V + E)** space.

The app runs both methods. If BFS proves 2 slots are enough and greedy needed more, the BFS
timetable is used (2 is the minimum whenever any clash exists). Otherwise the greedy timetable is used.

## Features

- **Three ways to enter data:** one-click examples, type or paste, or drag and drop a `.txt` / `.csv` file.
  A live counter shows how many students and courses were found and points to badly formatted lines.
- **Exam settings:** first exam day, any number of daily sessions, and an option to skip weekends.
- **Summary card:** the number of slots and days and why the final timetable was chosen.
- **Timetable** grouped by day, with **Download CSV** and **Print** buttons.
- **Students** tab: every student's personal exam list, with search.
- **Clash graph** with a **step-by-step player**. *Watch Greedy* places courses one at a time in Merge Sort
  order, and *Watch BFS* shows the 2-slot check, including the clash that ends it. Useful for the demo.
- **Algorithm details:** a comparison table (slots, time, basic steps, clash-free) and the full Merge Sort, Greedy and BFS traces.
- Press **Ctrl + Enter** to generate. The layout also works on phones.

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

| File | Purpose | Courses | Clashes | Greedy | BFS 2-slot check | Final |
|---|---|---|---|---|---|---|
| `1_small_dry_run.txt` | Hand dry run | 6 | 8 | 3 | No (triangle) | 3 |
| `2_medium_university.txt` | Realistic: 45 students, 3 years | 16 | 58 | 7 | No | 7 |
| `3_crown_worst_case.txt` | Greedy's bad case | 8 | 12 | **4** | **Yes, 2 slots** | 2 |
| `4_dense_complete.txt` | Every pair clashes (K₆) | 6 | 15 | 6 | No | 6 |

## Project structure

```
app.py                     Flask server and JSON API
benchmark.py               Timing experiment on growing inputs
timetable/
  graph_builder.py         Parse enrollments, build the conflict graph
  coloring.py              Merge Sort, greedy, BFS 2-slot check, validity check
  scheduler.py             Map colors to dates and sessions, per-student view
static/                    Web interface (HTML, CSS, JavaScript)
datasets/                  Sample inputs
tests/                     pytest unit tests
docs/REPORT_NOTES.md       Pseudocode, dry run and complexity analysis for the report
docs/Analysis_PBL_Report.docx  Project report (Word)
docs/screenshots/          Screenshots of the interface used in the report
```
