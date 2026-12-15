"use strict";
const $ = (id) => document.getElementById(id);
let rows = [];
function median(x) {
  const a = [...x].sort((a, b) => a - b);
  return (a[Math.floor((a.length - 1) / 2)] + a[Math.floor(a.length / 2)]) / 2;
}
function group(items, key) {
  const map = new Map();
  for (const r of items) {
    let k = key === "both" ? r.queue + " " + r.priority : r[key];
    if (!map.has(k)) map.set(k, []);
    map.get(k).push(r);
  }
  return map;
}
function chart() {
  const key = $("dimension").value,
    metric = $("metric").selectedIndex;
  const values = Array.from(group(rows, key), ([label, t]) => {
    const h = t
      .filter((r) => r.status === "Resolved")
      .map((r) => r.hours)
      .sort((a, b) => a - b);
    return [
      label,
      t.length,
      h.length,
      [
        t.length,
        t.length - h.length,
        h.length ? median(h) : null,
        h[Math.ceil(0.9 * h.length) - 1] ?? null,
        t.reduce((s, r) => s + r.reopened, 0),
      ][metric],
    ];
  }).sort((a, b) => a[0].localeCompare(b[0]));
  const max = Math.max(1, ...values.map((v) => v[3]));
  $("unit").textContent = $("metric").value;
  $("groups").replaceChildren();
  for (const line of values) {
    const tr = $("groups").insertRow();
    for (const v of line) tr.insertCell().textContent = v ?? "N/A";
    const p = document.createElement("progress");
    p.max = max;
    p.value = line[3] ?? 0;
    p.setAttribute("aria-label", line[0] + " relative value");
    tr.insertCell().append(p);
  }
  const col = { queue: "queue_name", month: "month_key", priority: "priority_code" }[key];
  $("query").textContent =
    "SELECT " +
    col +
    ", COUNT(*) AS tickets, COUNT(hours) AS resolved\nFROM ticket_detail\nGROUP BY " +
    col +
    " ORDER BY " +
    col +
    ";";
}
function model() {
  const latest = rows.reduce((m, r) => (r.month > m ? r.month : m), ""),
    resolved = rows.filter((t) => t.status === "Resolved");
  const train = resolved.filter((r) => r.month < latest),
    test = resolved.filter((r) => r.month === latest);
  if (!train.length || !test.length) {
    $("score").textContent = "Need resolved tickets in both the final month and an earlier month.";
    return;
  }
  const key = $("feature").value,
    base = median(train.map((r) => r.hours)),
    pred = new Map();
  for (const [k, g] of group(train, key)) pred.set(k, median(g.map((r) => r.hours)));
  let baseline = 0,
    error = 0;
  for (const [k, g] of group(test, key))
    for (const r of g) {
      baseline += Math.abs(r.hours - base);
      error += Math.abs(r.hours - (pred.get(k) ?? base));
    }
  $("score").textContent =
    train.length +
    " training / " +
    test.length +
    " held out in " +
    latest +
    "\nBaseline MAE " +
    (baseline / test.length).toFixed(2) +
    " h · Model MAE " +
    (error / test.length).toFixed(2) +
    " h\n" +
    (error < baseline
      ? "Grouping reduced error on this split."
      : "Grouping did not improve on the baseline.");
}
function load(text) {
  try {
    const valid = ServiceDesk.parse(text);
    rows = valid;
    $("quality").textContent =
      rows.length +
      " unique tickets · 8 columns · " +
      group(rows, "month").size +
      " opening months · " +
      rows.filter((r) => r.status === "Open").length +
      " open";
    chart();
    model();
  } catch (e) {
    $("quality").textContent =
      "Rejected. " + e.message + " · Keeping " + rows.length + " previous rows.";
  }
}
$("dimension").onchange = $("metric").onchange = chart;
$("feature").onchange = model;
$("file").onchange = async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  try {
    if (f.size > 2097152) throw Error();
    load(await f.text());
  } catch {
    $("quality").textContent = "Cannot read file. Use a CSV under 2 MiB.";
  }
  e.target.value = "";
};
$("bad").onclick = () => load(ServiceDesk.csv([rows[0], rows[0]]));
$("restore").onclick = () => load(SERVICE_DESK_CSV);
$("csv").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([ServiceDesk.csv(rows)], { type: "text/csv" }));
  a.download = "clean.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
};
load(SERVICE_DESK_CSV);
