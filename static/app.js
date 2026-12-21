// Front-end for the exam timetable generator.
const $ = (id) => document.getElementById(id);

// Distinct slot colors (light enough for dark text)
const PALETTE = [
  "#7eb6ff", "#ffb870", "#8fd694", "#f59b9b", "#c3a6ff", "#ffe27a",
  "#7ddcd3", "#f6a6d7", "#b8c96b", "#d9b38c", "#a3c4dc", "#e0a3a3",
];
const slotColor = (i) => PALETTE[i % PALETTE.length];

let lastData = null;
let network = null;
let datasets = [];

async function loadDatasets() {
  const res = await fetch("/api/datasets");
  datasets = await res.json();
  const sel = $("dataset");
  sel.innerHTML = '<option value="">-- choose --</option>' +
    datasets.map((d, i) => `<option value="${i}">${d.name}</option>`).join("");
  sel.value = "0";
  $("input").value = datasets[0]?.content ?? "";
}

$("dataset").addEventListener("change", (e) => {
  if (e.target.value === "") return;
  $("format").value = "text";
  $("input").value = datasets[+e.target.value].content;
});

$("file").addEventListener("change", async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  $("input").value = await f.text();
  $("format").value = f.name.toLowerCase().endsWith(".csv") ? "csv" : "text";
  $("dataset").value = "";
});

$("run").addEventListener("click", solve);

async function solve() {
  $("error").textContent = "";
  const body = {
    text: $("input").value,
    format: $("format").value,
    start_date: $("start").value,
    sessions: $("sessions").value.split("\n"),
    skip_weekends: $("weekends").checked,
  };
  $("run").disabled = true;
  $("run").textContent = "Running...";
  try {
    const res = await fetch("/api/solve", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) { $("error").textContent = data.error || "Request failed"; return; }
    lastData = data;
    render();
  } catch (err) {
    $("error").textContent = "Could not reach the server: " + err;
  } finally {
    $("run").disabled = false;
    $("run").textContent = "Generate timetable";
  }
}

function render() {
  const d = lastData;
  $("stats").innerHTML = [
    ["Students", d.stats.students], ["Courses (vertices)", d.stats.courses],
    ["Clashes (edges)", d.stats.conflicts], ["Max degree", d.stats.max_degree],
  ].map(([k, v]) => `<div class="stat"><b>${v}</b><span>${k}</span></div>`).join("");

  renderComparison();

  const ran = Object.entries(d.results).filter(([, r]) => r.timetable);
  const viewSel = $("view-algo");
  viewSel.innerHTML = ran.map(([k, r]) =>
    `<option value="${k}">${r.algorithm} (${r.num_colors} slots)${k === d.chosen ? " - final" : ""}</option>`).join("");
  viewSel.value = d.chosen;  // always open on the final timetable
  renderView();
}

function renderComparison() {
  const g = lastData.results.greedy;
  const b = lastData.results.bfs;
  const bfsResult = lastData.stats.courses === 0 ? "-"
    : b.bipartite ? `Yes: ${b.num_colors} slot(s) are enough`
    : `No: ${escapeHtml(b.conflict[0])} and ${escapeHtml(b.conflict[1])} form an odd cycle`;
  $("comparison").innerHTML = `<table>
    <thead><tr><th>Algorithm</th><th>Result</th><th>Time (ms)</th><th>Basic operations</th><th>Clash-free</th></tr></thead>
    <tbody>
      <tr><td>Merge Sort + Greedy</td><td>${g.num_colors} slots</td><td class="num">${g.time_ms}</td>
          <td class="num">${g.operations.toLocaleString()}</td><td>${g.valid ? "Yes" : "<b style='color:var(--bad)'>NO</b>"}</td></tr>
      <tr><td>BFS 2-slot check</td><td>${bfsResult}</td><td class="num">${b.time_ms}</td>
          <td class="num">${b.operations.toLocaleString()}</td><td>${b.bipartite ? (b.valid ? "Yes" : "NO") : "-"}</td></tr>
    </tbody></table>`;
  const chosen = lastData.results[lastData.chosen];
  let why;
  if (lastData.chosen === "bfs") {
    why = `BFS found a 2-slot timetable, better than greedy's ${g.num_colors}. Two slots is the minimum whenever any clash exists, so this is optimal.`;
  } else if (b.bipartite) {
    why = `Greedy already uses ${g.num_colors} slot(s), as few as BFS, so the greedy timetable is used.`;
  } else {
    why = `2 slots are not possible (BFS found an odd cycle), so the greedy timetable is used.`;
  }
  $("final").innerHTML = `<b>Final timetable: ${chosen.num_colors} exam slot(s)</b> using ${chosen.algorithm}. ${why}`;
}

$("view-algo").addEventListener("change", renderView);

function renderView() {
  const key = $("view-algo").value;
  const r = lastData?.results[key];
  if (!r) return;
  renderGraph(r);
  renderTimetable(r);
  renderStudents(r);
  // show both traces so the BFS steps are visible even when 2 slots fail
  $("trace").innerHTML = ["greedy", "bfs"].map((k) => {
    const res = lastData.results[k];
    return `<h3>${res.algorithm}</h3><ol>${res.trace.map((t) => `<li>${escapeHtml(t)}</li>`).join("")}</ol>`;
  }).join("");
}

function renderGraph(r) {
  const nodes = lastData.nodes.map((n) => ({
    id: n.id,
    label: n.id,
    title: `${n.id}\nSlot ${r.coloring[n.id] + 1}\nDegree ${n.degree}`,
    color: { background: slotColor(r.coloring[n.id]), border: "#33415580" },
    font: { size: 15 },
  }));
  const edges = lastData.edges.map((e) => ({
    from: e.from, to: e.to, label: String(e.shared),
    width: 1 + Math.min(e.shared, 6) * 0.5, color: { color: "#94a3b8" }, font: { size: 11, color: "#64748b" },
  }));
  const options = {
    nodes: { shape: "ellipse", margin: 8 },
    edges: { smooth: false },
    physics: { solver: "forceAtlas2Based", stabilization: { iterations: 200 } },
    interaction: { hover: true },
  };
  if (network) network.destroy();
  network = new vis.Network($("network"), { nodes, edges }, options);
  $("legend").innerHTML = Array.from({ length: r.num_colors }, (_, i) =>
    `<span><i style="background:${slotColor(i)}"></i>Slot ${i + 1}</span>`).join("");
}

function renderTimetable(r) {
  const rows = r.timetable.map((t) => `<tr>
      <td><span class="chip" style="background:${slotColor(t.slot - 1)}">Slot ${t.slot}</span></td>
      <td>${t.weekday}, ${t.date}</td>
      <td>${escapeHtml(t.session)}</td>
      <td>${t.courses.map((c) => `<span class="chip" style="background:${slotColor(t.slot - 1)}">${escapeHtml(c.course)} · ${c.students}</span>`).join("")}</td>
    </tr>`).join("");
  $("timetable").innerHTML = `<table>
    <thead><tr><th>Slot</th><th>Date</th><th>Session</th><th>Exams (course · students)</th></tr></thead>
    <tbody>${rows}</tbody></table>`;
}

function renderStudents(r) {
  const q = $("student-search").value.trim().toLowerCase();
  const rows = Object.entries(r.students)
    .filter(([s]) => !q || s.toLowerCase().includes(q))
    .map(([s, exams]) => `<tr><td>${escapeHtml(s)}</td><td>${exams.map((e) =>
      `<span class="chip" style="background:${slotColor(e.slot - 1)}" title="${e.date} ${escapeHtml(e.session)}">${escapeHtml(e.course)} · S${e.slot}</span>`).join("")}</td></tr>`)
    .join("");
  $("students").innerHTML = `<table><thead><tr><th>Student</th><th>Exams (in order)</th></tr></thead><tbody>${rows}</tbody></table>`;
}

$("student-search").addEventListener("input", () => {
  const r = lastData?.results[$("view-algo").value];
  if (r) renderStudents(r);
});

document.querySelectorAll("#tabs button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("active", x === b));
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.id === "tab-" + b.dataset.tab));
  if (b.dataset.tab === "graph" && network) network.fit();
}));

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

$("start").value = new Date().toISOString().slice(0, 10);
loadDatasets().then(solve);
