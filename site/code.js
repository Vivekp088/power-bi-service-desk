"use strict";
const $ = (id) => document.getElementById(id);
const tasks = [
  [
    "Which queue has the most tickets?",
    "Applications has 164 tickets. Try counting only open tickets instead.",
    `SELECT queue_name, COUNT(*) AS volume
FROM ticket_detail
GROUP BY queue_name
ORDER BY volume DESC;`,
    `counts = {}
for row in tickets:
    team = row["queue_name"]
    counts[team] = counts.get(team, 0) + 1

for team in sorted(counts, key=counts.get, reverse=True):
    print(team, counts[team])`,
  ],
  [
    "How long do resolved cases take?",
    "545 cases have a resolution time. Average duration rounds to 10.7 hours.",
    `SELECT COUNT(hours) AS resolved,
       ROUND(AVG(hours), 1) AS avg_hours
FROM ticket_detail;`,
    `hours = [t["hours"] for t in tickets
         if t["hours"] is not None]
print(len(hours), round(sum(hours) / len(hours), 1))`,
  ],
  [
    "How many cases are still open?",
    "55 open tickets. Add a priority filter to isolate urgent work.",
    "SELECT COUNT(*) AS backlog FROM ticket_detail\nWHERE status = 'Open';",
    'print(sum(1 for t in tickets if t["status"] == "Open"))',
  ],
];
const drafts = new Map();
let lang = "sql",
  active = null;
function key() {
  return lang + $("exercise").selectedIndex;
}
function stop() {
  if (!active) return;
  clearTimeout(active.timer);
  active.port.close();
  active.frame.remove();
  active = null;
  $("run").disabled = false;
  $("stop").disabled = true;
  $("status").textContent = "Stopped.";
}
function select(k) {
  stop();
  lang = k;
  const sql = k === "sql",
    t = tasks[$("exercise").selectedIndex];
  for (const id of ["sql", "python"]) $(id).setAttribute("aria-pressed", String(id === k));
  $("editor").value = drafts.get(key()) ?? t[sql ? 2 : 3];
  $("language").textContent = sql ? "SQL editor" : "Python editor";
  $("prompt").textContent = t[0];
  $("answer").textContent = t[1];
  $("hint").textContent = sql
    ? "One read-only SELECT or WITH statement. The first 100 rows are shown."
    : "Skulpt runs a subset of Python 3. Use print() to see results. The first line initializes tickets.";
  $("result").replaceChildren();
  $("console").hidden = true;
  $("status").textContent = "Ready to run";
}
async function asset(url, binary = false) {
  const r = await fetch(url);
  if (!r.ok) throw Error("Could not load " + url);
  return binary ? new Uint8Array(await r.arrayBuffer()) : r.text();
}
async function run() {
  if (active) return;
  const code = $("editor").value;
  const frame = document.createElement("iframe"),
    { port1: port, port2 } = new MessageChannel();
  const job = (active = { frame, port });
  frame.hidden = true;
  frame.sandbox = "allow-scripts";
  frame.title = "Code execution";
  $("run").disabled = true;
  $("stop").disabled = false;
  $("result").replaceChildren();
  $("console").hidden = true;
  $("status").textContent = "Loading the local runtime…";
  function finish(message) {
    if (job !== active) return;
    stop();
    $("status").textContent = message;
  }
  job.timer = setTimeout(() => finish("Loading timed out. Check your connection."), 30000);
  try {
    const input = { code, lang },
      libs = lang === "sql" ? ["lib/sql-wasm.js"] : ["lib/skulpt.min.js", "lib/skulpt-stdlib.js"];
    const source = (await Promise.all([...libs, "execute.js"].map((f) => asset(f)))).join("\n;\n");
    if (lang === "sql")
      [input.wasm, input.db] = await Promise.all(
        ["lib/sql-wasm.wasm", "files/warehouse.sqlite"].map((f) => asset(f, true)),
      );
    else
      input.rows = ServiceDesk.parse(SERVICE_DESK_CSV).map((t) => ({
        ticket_id: t.id,
        month_key: t.month,
        queue_name: t.queue,
        priority_code: t.priority,
        status: t.status,
        hours: t.hours,
        target_hours: t.target,
        reopened: t.reopened,
        within_target: Number(t.hours !== null && t.hours <= t.target),
      }));
    if (job !== active) return;
    port.onmessage = ({ data }) => {
      if (job !== active) return;
      if (data?.error) return finish(String(data.error));
      if (typeof data?.output === "string") {
        $("console").hidden = false;
        $("console").textContent = data.output.slice(0, 16000);
        return finish("Python completed");
      }
      if (!Array.isArray(data?.rows) || !Array.isArray(data.columns))
        return finish("Invalid result");
      for (const [i, line] of [data.columns, ...data.rows.slice(0, 100)].entries()) {
        const row = $("result").insertRow();
        for (const cell of line.slice(0, 30)) {
          let c = document.createElement(i ? "td" : "th");
          c.textContent = String(cell);
          row.append(c);
        }
      }
      finish(data.rows.length > 100 ? "First 100 rows" : data.rows.length + " rows returned");
    };
    frame.onload = () => {
      if (job !== active) return;
      clearTimeout(job.timer);
      job.timer = setTimeout(() => finish("Time limit reached. Try a smaller calculation."), 7500);
      $("status").textContent = "Running…";
      frame.contentWindow.postMessage({ input, source }, "*", [port2]);
    };
    frame.src = "sandbox.html";
    document.body.append(frame);
  } catch (e) {
    finish(e.message);
  }
}
$("editor").oninput = () => drafts.set(key(), $("editor").value);
$("editor").onkeydown = (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    run();
  }
};
$("run").onclick = run;
$("stop").onclick = stop;
$("exercise").onchange = () => select(lang);
$("reset").onclick = () => {
  drafts.delete(key());
  select(lang);
};
$("sql").onclick = () => select("sql");
$("python").onclick = () => select("python");
$("download").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([$("editor").value], { type: "text/plain" }));
  a.download = "exercise." + (lang === "sql" ? "sql" : "py");
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
select(lang);
