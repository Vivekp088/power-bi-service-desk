(() => {
  const $ = (id) => document.getElementById(id),
    raw = ServiceDesk.parse(SERVICE_DESK_CSV);
  let sql,
    selected,
    team,
    job = 0;
  for (let m of [...new Set(raw.map((x) => x.month))].sort())
    $("month").add(new Option(m, m));
  function update(name) {
    job++;
    $("check").textContent = "";
    const month = $("month").value,
      priority = $("priority").value,
      data = ServiceDesk.filter(raw, { month, priority }),
      overall = ServiceDesk.metrics(data),
      groups = ServiceDesk.groups(data, "queue").sort(
        (a, b) => b.misses - a.misses,
      );
    $("lead").textContent =
      overall.misses +
      " of " +
      overall.resolved +
      " resolved tickets exceeded their targets. " +
      overall.open +
      " open tickets excluded.";
    team = groups.find((x) => x.name === name) || groups[0];
    $("bars").replaceChildren(
      ...groups.map((g) => {
        let b = document.createElement("button"),
          bar = document.createElement("i");
        b.setAttribute("aria-pressed", team === g);
        bar.style.width =
          (100 * g.misses) / Math.max(1, groups[0].misses) + "%";
        b.append(g.name, bar, String(g.misses));
        b.onclick = () => update(g.name);
        return b;
      }),
    );
    $("team").textContent = team.name;
    $("score").textContent = team.misses + " of " + team.resolved;
    $("story").textContent = team.resolved
      ? ((100 * team.misses) / team.resolved).toFixed(1) +
        "% of resolved tickets ran late. Compare the rate with the count before moving staff."
      : "No resolved tickets.";
    selected = data
      .filter(
        (x) =>
          x.queue === team.name &&
          x.status === "Resolved" &&
          x.hours > x.target,
      )
      .sort((a, b) => b.hours - b.target - a.hours + a.target);
    $("title").textContent =
      team.name + " · " + selected.length + " missed targets";
    document.querySelector("tbody").replaceChildren(
      ...selected.map((x) => {
        const tr = document.createElement("tr");
        for (let v of [
          x.id,
          x.month,
          x.priority,
          x.hours,
          x.target,
          "+" + (x.hours - x.target) + " h",
        ])
          tr.insertCell().textContent = v;
        return tr;
      }),
    );
    sql =
      "SELECT TicketID FROM tickets WHERE Status='Resolved' AND Hours>TargetHours AND " +
      ["Queue", "OpenedMonth", "Priority"]
        .map((k, i) => [k, [team.name, month, priority][i]])
        .filter((x) => x[1])
        .map(([k, v]) => k + "='" + v.replaceAll("'", "''") + "'")
        .join(" AND ") +
      " ORDER BY TicketID";
    $("sql").textContent = sql;
  }
  $("month").onchange = $("priority").onchange = () => update(team.name);
  $("inspect").onclick = () => $("list").focus();
  $("save").onclick = () => {
    let a = document.createElement("a");
    a.download = "review.txt";
    a.href = URL.createObjectURL(
      new Blob([
        [
          $("lead").textContent,
          $("note").value,
          sql,
          ServiceDesk.csv(selected),
        ].join("\n"),
      ]),
    );
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  const setup =
    "CREATE TABLE tickets (TicketID INTEGER, OpenedMonth VARCHAR, Queue VARCHAR, Priority VARCHAR, Status VARCHAR, Hours INTEGER, TargetHours INTEGER); INSERT INTO tickets VALUES " +
    raw
      .map(
        (x) =>
          "(" +
          [
            x.id,
            "'" + x.month + "'",
            "'" + x.queue + "'",
            "'" + x.priority + "'",
            "'" + x.status + "'",
            x.hours ?? "NULL",
            x.target,
          ].join(",") +
          ")",
      )
      .join(",");
  async function verify(duck) {
    const token = ++job,
      query = sql;
    let worker, db, c, url, ids;
    $("check").textContent = "Loading engine…";
    try {
      if (duck) {
        const base =
          "https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.32.0/dist/";
        const d = await import("./duck-client.js");
        url = URL.createObjectURL(
          new Blob(
            ["importScripts('" + base + "duckdb-browser-mvp.worker.js')"],
            { type: "text/javascript" },
          ),
        );
        worker = new Worker(url);
        db = new d.AsyncDuckDB(new d.VoidLogger(), worker);
        await Promise.race([
          db.instantiate(base + "duckdb-mvp.wasm"),
          new Promise((_, reject) => setTimeout(reject, 45000)),
        ]);
        c = await db.connect();
        await c.query(setup);
        ids = (await c.query(query)).toArray().map((x) => Number(x.TicketID));
      } else {
        const SQL = await initSqlJs({ locateFile: (f) => "lib/" + f });
        db = new SQL.Database();
        db.run(setup);
        ids = (db.exec(query)[0]?.values || []).flat();
      }
      if (token === job)
        $("check").textContent =
          JSON.stringify(ids) ===
          JSON.stringify(selected.map((x) => x.id).sort((a, b) => a - b))
            ? "Verified all " + ids.length + " ticket IDs."
            : "Mismatch. Review filters.";
    } catch {
      if (token === job)
        $("check").textContent =
          "Engine unavailable. Try the local SQLite check.";
    } finally {
      if (c) await c.close();
      if (worker) worker.terminate();
      else db?.close();
      if (url) URL.revokeObjectURL(url);
    }
  }
  $("verify").onclick = () => verify(false);
  $("duck").onclick = () => verify(true);
  update();
})();
