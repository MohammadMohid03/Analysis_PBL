// Front-end for the exam timetable generator.
const $ = (id) => document.getElementById(id);

// Slot colors: light enough for dark text, distinct from each other
const PALETTE = [
  "#8ec5ff", "#ffc27a", "#9be0a0", "#f7a7a7", "#cdb4ff", "#ffe48a",
  "#86e1d8", "#f8b4de", "#c3d47a", "#e3bf98", "#aecbe0", "#e6aaaa",
];
const UNSET = "#e6eaf0";
const slotColor = (i) => PALETTE[i % PALETTE.length];

// Friendly names for the sample files
const EXAMPLES = {
  "1_small_dry_run.txt": ["Small class (6 students)", "Used for the hand dry run. Needs 3 slots."],
  "2_medium_university.txt": ["University (45 students)", "Realistic data across 3 years, 16 courses."],
  "3_crown_worst_case.txt": ["Tricky case for Greedy", "Greedy needs 4 slots, BFS finds 2."],
  "4_dense_complete.txt": ["Every course clashes", "One student takes all 6 courses, so 6 slots."],
};

const state = {
  datasets: [],
  data: null,          // last server response
  network: null,
  nodes: null,         // vis DataSet
  edges: null,
  gmode: "final",
  step: 0,
  timer: null,
};

// ------------------------------------------------------------------ input
async function loadExamples() {
  const res = await fetch("/api/datasets");
  state.datasets = await res.json();
  $("example-list").innerHTML = state.datasets.map((d, i) => {
    const [title, desc] = EXAMPLES[d.name] || [d.name, ""];
    return `<button class="example" data-i="${i}"><b>${esc(title)}</b><span>${esc(desc)}</span></button>`;
  }).join("");
  $("example-list").querySelectorAll(".example").forEach((b) =>
    b.addEventListener("click", () => pickExample(+b.dataset.i)));
}

function pickExample(i) {
  document.querySelectorAll(".example").forEach((b) => b.classList.toggle("on", +b.dataset.i === i));
  $("input").value = state.datasets[i].content;
  updateLive();
}

function setInputMode(mode) {
  document.querySelectorAll("#input-mode button").forEach((b) => b.classList.toggle("on", b.dataset.mode === mode));
  $("mode-examples").classList.toggle("hidden", mode !== "examples");
  $("mode-upload").classList.toggle("hidden", mode !== "upload");
  if (mode === "type") $("input").focus();
}
document.querySelectorAll("#input-mode button").forEach((b) =>
  b.addEventListener("click", () => setInputMode(b.dataset.mode)));

function detectFormat(text) {
  const first = text.split("\n").map((l) => l.trim()).find((l) => l && !l.startsWith("#")) || "";
  return !first.includes(":") && first.includes(",") ? "csv" : "text";
}

// Quick client-side parse just for the live counter and warnings
function updateLive() {
  const text = $("input").value;
  const format = detectFormat(text);
  $("format-label").innerHTML = format === "csv"
    ? "Detected CSV: <code>student,course</code> per row"
    : "One student per line: <code>Name: Course1, Course2</code>";
  const students = new Set(), courses = new Set(), bad = [];
  text.split("\n").forEach((raw, idx) => {
    const line = raw.trim();
    if (!line || line.startsWith("#")) return;
    if (format === "csv") {
      const [s, c] = line.split(",").map((x) => x && x.trim());
      if (!s || !c) { bad.push(idx + 1); return; }
      if (["student", "student_id", "name"].includes(s.toLowerCase())) return;
      students.add(s); courses.add(c);
    } else {
      const k = line.indexOf(":");
      const list = k < 0 ? [] : line.slice(k + 1).split(",").map((c) => c.trim()).filter(Boolean);
      if (k <= 0 || !list.length) { bad.push(idx + 1); return; }
      students.add(line.slice(0, k).trim());
      list.forEach((c) => courses.add(c));
    }
  });
  let html = students.size
    ? `<b>${students.size}</b> student${students.size === 1 ? "" : "s"} · <b>${courses.size}</b> course${courses.size === 1 ? "" : "s"} found`
    : "No enrollments yet.";
  if (bad.length) html += ` · <span class="warn">check line${bad.length > 1 ? "s" : ""} ${bad.slice(0, 5).join(", ")}${bad.length > 5 ? "…" : ""}</span>`;
  $("live").innerHTML = html;
}
$("input").addEventListener("input", () => {
  document.querySelectorAll(".example").forEach((b) => b.classList.remove("on"));
  updateLive();
});
$("clear-btn").addEventListener("click", () => {
  $("input").value = "";
  document.querySelectorAll(".example").forEach((b) => b.classList.remove("on"));
  updateLive();
  setInputMode("type");
});

// file upload + drag and drop
async function readFile(f) {
  if (!f) return;
  $("input").value = await f.text();
  document.querySelectorAll(".example").forEach((b) => b.classList.remove("on"));
  updateLive();
  $("live").innerHTML = `Loaded <b>${esc(f.name)}</b> · ` + $("live").innerHTML;
}
$("file").addEventListener("change", (e) => readFile(e.target.files[0]));
const drop = $("drop");
["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", (e) => readFile(e.dataTransfer.files[0]));

// sessions editor
function addSession(value = "") {
  const row = document.createElement("div");
  row.className = "session-row";
  row.innerHTML = `<span class="tag"></span><input value="${esc(value)}" placeholder="e.g. 09:00 - 12:00">
    <button class="icon-x" title="Remove session" aria-label="Remove session">×</button>`;
  row.querySelector("button").addEventListener("click", () => {
    if ($("sessions").children.length > 1) { row.remove(); relabelSessions(); }
  });
  $("sessions").appendChild(row);
  relabelSessions();
  return row;
}
function relabelSessions() {
  [...$("sessions").children].forEach((r, i) => { r.querySelector(".tag").textContent = `Session ${i + 1}`; });
}
$("add-session").addEventListener("click", () => addSession().querySelector("input").focus());

// ------------------------------------------------------------------ run
$("run").addEventListener("click", solve);
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") solve();
});

async function solve() {
  hideError();
  const text = $("input").value;
  if (!text.trim()) { showError("Please choose an example or enter some enrollments first."); return; }
  const body = {
    text,
    format: detectFormat(text),
    start_date: $("start").value,
    sessions: [...$("sessions").querySelectorAll("input")].map((i) => i.value),
    skip_weekends: $("weekends").checked,
  };
  const btn = $("run");
  btn.disabled = true;
  btn.querySelector(".btn-label").textContent = "Generating…";
  btn.querySelector(".kbd").outerHTML = '<span class="kbd spinner"></span>';
  try {
    const res = await fetch("/api/solve", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) { showError(data.error || "Something went wrong."); return; }
    state.data = data;
    render();
    if (window.innerWidth < 980) $("results").scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    showError("Could not reach the server. Is app.py still running?");
  } finally {
    btn.disabled = false;
    btn.querySelector(".btn-label").textContent = "Generate timetable";
    btn.querySelector(".spinner").outerHTML = '<span class="kbd">Ctrl + Enter</span>';
  }
}

function showError(msg) { $("error").textContent = msg; $("error").classList.remove("hidden"); }
function hideError() { $("error").classList.add("hidden"); }

const finalResult = () => state.data.results[state.data.chosen];

// ------------------------------------------------------------------ render
function render() {
  $("empty").classList.add("hidden");
  $("results").classList.remove("hidden");
  renderSummary();
  renderTimetable();
  renderStudents();
  renderDetails();
  buildGraph();
  setGraphMode("final");
}

function renderSummary() {
  const d = state.data, r = finalResult(), g = d.results.greedy, b = d.results.bfs;
  const days = [...new Set(r.timetable.map((t) => t.date))];
  const first = r.timetable[0], last = r.timetable[r.timetable.length - 1];
  let why;
  if (d.chosen === "bfs") why = `BFS found a 2-slot timetable, better than Greedy's ${g.num_colors}. This is the minimum possible.`;
  else if (b.bipartite) why = `Greedy already uses the fewest slots possible.`;
  else why = `BFS showed 2 slots are not enough (${esc(b.conflict[0])} and ${esc(b.conflict[1])} are part of an odd cycle), so the Greedy timetable is used.`;
  const busiest = d.nodes.reduce((a, n) => (n.degree > a.degree ? n : a), d.nodes[0]);
  $("summary").innerHTML = `
    <div class="hero">
      <div class="hero-big">${r.num_colors}</div>
      <div>
        <h2>exam slot${r.num_colors === 1 ? "" : "s"} over ${days.length} day${days.length === 1 ? "" : "s"}, with no clashes</h2>
        <p>${!first ? "" : days.length === 1 ? `All on ${fmtDate(first.date)}. ` : `From ${fmtDate(first.date)} to ${fmtDate(last.date)}. `}${why}</p>
      </div>
    </div>
    <div class="stats">
      <div class="stat"><b>${d.stats.students}</b><span>Students</span></div>
      <div class="stat"><b>${d.stats.courses}</b><span>Courses</span></div>
      <div class="stat"><b>${d.stats.conflicts}</b><span>Clashing course pairs</span></div>
      <div class="stat"><b>${esc(busiest?.id ?? "-")}</b><span>Most clashes (${busiest?.degree ?? 0})</span></div>
    </div>`;
}

function renderTimetable() {
  const r = finalResult();
  $("tt-caption").textContent = `Made with ${r.algorithm}. Each chip shows the course and how many students sit it.`;
  const byDate = new Map();
  r.timetable.forEach((t) => {
    if (!byDate.has(t.date)) byDate.set(t.date, []);
    byDate.get(t.date).push(t);
  });
  let dayNo = 0;
  $("timetable").innerHTML = [...byDate.entries()].map(([date, slots]) => `
    <div class="day">
      <div class="day-head">Day ${++dayNo}: ${fmtDate(date)} <span>${slots.reduce((n, s) => n + s.courses.length, 0)} exam(s)</span></div>
      ${slots.map((s) => `
        <div class="session">
          <div class="session-time">${esc(s.session)}
            <small><span class="slot-tag" style="background:${slotColor(s.slot - 1)}">Slot ${s.slot}</span></small>
          </div>
          <div>${s.courses.map((c) =>
            `<span class="chip" style="background:${slotColor(s.slot - 1)}">${esc(c.course)}<i>${c.students} student${c.students === 1 ? "" : "s"}</i></span>`).join("")}
          </div>
        </div>`).join("")}
    </div>`).join("");
}

$("csv-btn").addEventListener("click", () => {
  const rows = [["Slot", "Date", "Day", "Session", "Course", "Students"]];
  finalResult().timetable.forEach((t) => t.courses.forEach((c) =>
    rows.push([t.slot, t.date, t.weekday, t.session, c.course, c.students])));
  const csv = rows.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.download = "exam_timetable.csv";
  a.click();
  URL.revokeObjectURL(a.href);
});
$("print-btn").addEventListener("click", () => { showTab("timetable"); window.print(); });

function renderStudents() {
  const r = finalResult();
  const q = $("student-search").value.trim().toLowerCase();
  const names = Object.keys(r.students).sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
  const shown = names.filter((s) => !q || s.toLowerCase().includes(q));
  $("student-count").textContent = q ? `${shown.length} of ${names.length} students` : `${names.length} students`;
  $("students").innerHTML = shown.map((s) => {
    const exams = r.students[s];
    return `<div class="student">
      <h4>${esc(s)} <span>✓ ${exams.length} exam${exams.length === 1 ? "" : "s"}, no clashes</span></h4>
      <ul>${exams.map((e) => `<li><span class="dot" style="background:${slotColor(e.slot - 1)}"></span>
        <span><b>${esc(e.course)}</b></span><span class="muted">${fmtDate(e.date, true)} · ${esc(e.session)}</span></li>`).join("")}</ul>
    </div>`;
  }).join("") || `<p class="muted">No student matches “${esc(q)}”.</p>`;
}
$("student-search").addEventListener("input", () => state.data && renderStudents());

function renderDetails() {
  const d = state.data, g = d.results.greedy, b = d.results.bfs;
  const bfsText = b.bipartite
    ? `<span class="yes">Yes</span>, ${b.num_colors} slot${b.num_colors === 1 ? "" : "s"} are enough`
    : `<span class="no">No</span>: ${esc(b.conflict[0])} and ${esc(b.conflict[1])} are part of an odd cycle`;
  $("comparison").innerHTML = `
    <table>
      <thead><tr><th>Algorithm</th><th>What it found</th><th>Time</th><th>Basic steps</th><th>Clash-free</th></tr></thead>
      <tbody>
        <tr><td><b>Merge Sort + Greedy</b><br><span class="muted small">O(V log V + E)</span></td>
            <td>${g.num_colors} slots</td><td>${g.time_ms} ms</td><td>${g.operations.toLocaleString()}</td>
            <td>${g.valid ? '<span class="yes">Yes</span>' : '<span class="no">No</span>'}</td></tr>
        <tr><td><b>BFS 2-slot check</b><br><span class="muted small">O(V + E)</span></td>
            <td>${bfsText}</td><td>${b.time_ms} ms</td><td>${b.operations.toLocaleString()}</td>
            <td>${b.bipartite ? (b.valid ? '<span class="yes">Yes</span>' : '<span class="no">No</span>') : "–"}</td></tr>
      </tbody>
    </table>
    <div class="note"><b>Final choice: ${esc(finalResult().algorithm)}</b>. If BFS proves 2 slots are enough and Greedy used more, BFS is used. Otherwise Greedy is used.</div>`;
  const merge = g.trace.filter((t) => t.trimStart().startsWith("merge"));
  const greedySteps = g.trace.filter((t) => !t.trimStart().startsWith("merge"));
  $("traces").innerHTML = `
    <details><summary>Merge Sort steps (${merge.length} merges)</summary><ol>${merge.map((t) => `<li>${esc(t.trim())}</li>`).join("")}</ol></details>
    <details><summary>Greedy steps</summary><ol>${greedySteps.map((t) => `<li>${esc(t)}</li>`).join("")}</ol></details>
    <details><summary>BFS steps</summary><ol>${b.trace.map((t) => `<li>${esc(t)}</li>`).join("")}</ol></details>`;
}

// ------------------------------------------------------------------ tabs
function showTab(name) {
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === name));
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("hidden", t.id !== "tab-" + name));
  if (name === "graph" && state.network) state.network.fit();
  if (name !== "graph") stopPlay();
}
document.querySelectorAll("#tabs button").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));

// ------------------------------------------------------------------ graph
const edgeId = (a, b) => (a < b ? `${a}|${b}` : `${b}|${a}`);

function buildGraph() {
  if (typeof vis === "undefined") {
    $("network").innerHTML = '<p class="muted" style="padding:20px">The graph needs an internet connection to load its drawing library.</p>';
    return;
  }
  const d = state.data;
  state.nodes = new vis.DataSet(d.nodes.map((n) => ({ id: n.id, label: n.id, degree: n.degree })));
  state.edges = new vis.DataSet(d.edges.map((e) => ({
    id: edgeId(e.from, e.to), from: e.from, to: e.to, label: String(e.shared),
  })));
  if (state.network) state.network.destroy();
  state.network = new vis.Network($("network"), { nodes: state.nodes, edges: state.edges }, {
    nodes: { shape: "ellipse", margin: 9, font: { size: 15, color: "#18202f" }, borderWidth: 1 },
    edges: { smooth: false, color: { color: "#a7b2c3" }, font: { size: 11, color: "#6b7687", strokeWidth: 3 }, width: 1.5 },
    physics: { solver: "forceAtlas2Based", stabilization: { iterations: 250 } },
    interaction: { hover: true, tooltipDelay: 120 },
  });
  state.network.once("stabilizationIterationsDone", () => state.network.setOptions({ physics: false }));
}

document.querySelectorAll("#graph-mode button").forEach((b) => b.addEventListener("click", () => setGraphMode(b.dataset.gmode)));

function setGraphMode(mode) {
  stopPlay();
  state.gmode = mode;
  document.querySelectorAll("#graph-mode button").forEach((b) => b.classList.toggle("on", b.dataset.gmode === mode));
  const steps = currentSteps();
  $("player").classList.toggle("hidden", mode === "final");
  $("order-strip").classList.toggle("hidden", mode !== "greedy");
  $("p-range").max = steps.length;
  state.step = mode === "final" ? 0 : 0;
  drawStep();
}

function currentSteps() {
  if (!state.data || state.gmode === "final") return [];
  return state.data.results[state.gmode].steps || [];
}

function drawStep() {
  if (!state.nodes) return;
  const d = state.data, steps = currentSteps(), i = state.step;
  const colors = {};            // course -> slot
  let current = null, hotEdges = [], clashEdge = null, caption = "", cls = "";

  if (state.gmode === "final") {
    Object.assign(colors, finalResult().coloring);
    caption = "";
  } else {
    for (let k = 0; k < i; k++) colors[steps[k].course ?? ""] = steps[k].slot;
    delete colors[""];
    const s = steps[i - 1];
    if (state.gmode === "greedy") {
      if (!s) caption = "Merge Sort has put the courses in order (most clashes first, shown above). Press ▶ to watch Greedy place them.";
      else {
        current = s.course;
        hotEdges = d.edges.filter((e) => e.from === s.course || e.to === s.course).map((e) => edgeId(e.from, e.to));
        const used = s.used.length ? `its clashing courses already use ${s.used.map((x) => `Slot ${x + 1}`).join(", ")}` : "none of its clashing courses has a slot yet";
        caption = `Step ${i}: <b>${esc(s.course)}</b>: ${used}, so it gets <b>Slot ${s.slot + 1}</b>, the earliest free one.`;
      }
      if (i === steps.length && steps.length) {
        caption += ` <br>Done: Greedy used <b>${d.results.greedy.num_colors} slots</b>.`;
        cls = "good";
      }
    } else {
      const b = d.results.bfs;
      if (!s) caption = "BFS tries to split all courses into just 2 slots, alternating level by level. Press ▶ to start.";
      else if (s.type === "start") { current = s.course; caption = `Step ${i}: start BFS at <b>${esc(s.course)}</b> and put it in Slot 1.`; }
      else if (s.type === "visit") {
        current = s.course; hotEdges = [edgeId(s.from, s.course)];
        caption = `Step ${i}: <b>${esc(s.course)}</b> clashes with ${esc(s.from)} (Slot ${2 - s.slot}), so it goes in the other slot: <b>Slot ${s.slot + 1}</b>.`;
      } else if (s.type === "clash") {
        clashEdge = edgeId(s.a, s.b);
        caption = `Step ${i}: <b>${esc(s.a)}</b> and <b>${esc(s.b)}</b> clash but would both need Slot ${s.slot + 1}. This is an odd cycle, so <b>2 slots are not enough</b>.`;
        cls = "bad";
      }
      if (i === steps.length && b.bipartite && steps.length) {
        caption += " <br>No clash found: <b>2 slots are enough</b>.";
        cls = "good";
      }
    }
  }

  state.nodes.update(d.nodes.map((n) => {
    const has = colors[n.id] !== undefined;
    const bg = has ? slotColor(colors[n.id]) : UNSET;
    const isCur = n.id === current;
    return {
      id: n.id,
      color: { background: bg, border: isCur ? "#18202f" : "#7b879a", highlight: { background: bg, border: "#18202f" } },
      borderWidth: isCur ? 4 : 1,
      font: { size: isCur ? 18 : 15, color: has ? "#18202f" : "#7b879a" },
      title: `${n.id}\nClashes with ${n.degree} course(s)` + (has ? `\nSlot ${colors[n.id] + 1}` : ""),
    };
  }));
  state.edges.update(d.edges.map((e) => {
    const id = edgeId(e.from, e.to);
    if (id === clashEdge) return { id, color: { color: "#c0392b" }, width: 5 };
    if (hotEdges.includes(id)) return { id, color: { color: "#2f5bea" }, width: 3 };
    return { id, color: { color: "#a7b2c3" }, width: 1.5 };
  }));

  // order strip (Merge Sort output) for greedy mode
  if (state.gmode === "greedy") {
    const order = d.results.greedy.order;
    $("order-strip").innerHTML = '<span class="lbl">Merge Sort order:</span>' + order.map((c, k) =>
      `<span class="o ${k < i - 1 ? "done" : ""} ${k === i - 1 ? "cur" : ""}">${esc(c)}</span>`).join("");
  }

  $("caption").className = "caption " + cls;
  $("caption").innerHTML = caption;
  $("p-range").value = i;
  $("p-count").textContent = steps.length ? `${i} / ${steps.length}` : "";

  const n = state.gmode === "final" ? finalResult().num_colors
    : Math.max(0, ...Object.values(colors).map((c) => c + 1));
  $("legend").innerHTML = Array.from({ length: n }, (_, k) =>
    `<span><span class="dot" style="background:${slotColor(k)}"></span>Slot ${k + 1}</span>`).join("")
    + (state.gmode !== "final" ? `<span><span class="dot" style="background:${UNSET};border:1px solid #9aa5b5"></span>Not placed yet</span>` : "");
}

function go(i) {
  const max = currentSteps().length;
  state.step = Math.max(0, Math.min(max, i));
  drawStep();
}
$("p-first").addEventListener("click", () => { stopPlay(); go(0); });
$("p-prev").addEventListener("click", () => { stopPlay(); go(state.step - 1); });
$("p-next").addEventListener("click", () => { stopPlay(); go(state.step + 1); });
$("p-last").addEventListener("click", () => { stopPlay(); go(currentSteps().length); });
$("p-range").addEventListener("input", (e) => { stopPlay(); go(+e.target.value); });
$("p-play").addEventListener("click", () => (state.timer ? stopPlay() : startPlay()));

function startPlay() {
  if (state.step >= currentSteps().length) go(0);
  $("p-play").textContent = "⏸";
  state.timer = setInterval(() => {
    if (state.step >= currentSteps().length) { stopPlay(); return; }
    go(state.step + 1);
  }, 1000);
}
function stopPlay() {
  clearInterval(state.timer);
  state.timer = null;
  $("p-play").textContent = "▶";
}

// ------------------------------------------------------------------ misc
$("help-btn").addEventListener("click", () => $("help").showModal());

function fmtDate(iso, short = false) {
  const d = new Date(iso + "T00:00:00");
  return d.toLocaleDateString(undefined, short
    ? { weekday: "short", day: "numeric", month: "short" }
    : { weekday: "long", day: "numeric", month: "long", year: "numeric" });
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ------------------------------------------------------------------ start
(async function init() {
  const today = new Date();
  $("start").value = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  addSession("09:00 - 12:00");
  addSession("14:00 - 17:00");
  try {
    await loadExamples();
    pickExample(0);
    solve();
  } catch {
    showError("Could not load the examples. Is app.py running?");
  }
})();
