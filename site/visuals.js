"use strict";
function svgTag(name, props, text) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(props)) n.setAttribute(key, value);
  if (text !== undefined) n.textContent = text;
  return n;
}
function drawBI() {
  const grid = $("distribution"),
    trend = $("trend"),
    matrix = $("matrix");
  grid.replaceChildren();
  trend.replaceChildren();
  matrix.replaceChildren();
  $("scope").textContent =
    current.length + " matching tickets · Select a queue or month to filter the report.";
  if (!current.length) {
    $("scope").textContent = "No tickets in this selection. Reset filters to start again.";
    return;
  }
  const groups = E.groups(current, "queue").sort((a, b) => b.tickets - a.tickets);
  const max = groups[0].tickets;
  function pick(key, v) {
    $(key).value = $(key).value === v ? "all" : v;
    render();
    $(key).focus({ preventScroll: true });
  }
  for (const r of groups) {
    const b = el("button");
    b.type = "button";
    b.className = "stack";
    const label = el("span", r.name),
      fig = svgTag("svg", {
        viewBox: "0 0 500 22",
        preserveAspectRatio: "none",
        "aria-hidden": true,
      });
    let from = 0;
    [r.within, r.misses, r.open].forEach((v, i) => {
      fig.append(
        svgTag("rect", {
          x: (500 * from) / max,
          y: 0,
          height: 22,
          width: (500 * v) / max,
          fill: ["#087f83", "#5553bb", "#e97850"][i],
        }),
      );
      from += v;
    });
    b.append(
      label,
      el("b", r.tickets + " total"),
      fig,
      el("span", r.within + " on time · " + r.misses + " late · " + r.open + " open"),
    );
    b.onclick = () => pick("queue", r.name);
    grid.append(b);
  }
  const months = E.groups(current, "month").sort((a, b) => a.name.localeCompare(b.name));
  const period = months.slice(-12);
  const svg = svgTag("svg", {
    viewBox: "0 0 460 182",
    role: "img",
    "aria-label": "Monthly intake. Exact values are available below.",
  });
  const peak = Math.max(...period.map((r) => r.tickets));
  for (let y of [22, 84, 146])
    svg.append(
      svgTag("line", {
        x1: 30,
        x2: 439,
        y1: y,
        y2: y,
        stroke: "#cdddea",
        "stroke-dasharray": "5 4",
      }),
    );
  const points = period.map((r, i) => [
    period.length === 1 ? 230 : 30 + (409 * i) / (period.length - 1),
    146 - (124 * r.tickets) / peak,
  ]);
  svg.append(
    svgTag("polygon", {
      points: [...points, [points.at(-1)[0], 146], [points[0][0], 146]].join(" "),
      fill: "#e0f5f3",
    }),
    svgTag("polyline", {
      points: points.join(" "),
      fill: "none",
      stroke: "#087f83",
      "stroke-width": 3,
    }),
  );
  const strip = el("div");
  strip.className = "months";
  points.forEach(([x, y], i) => {
    const r = period[i];
    svg.append(svgTag("circle", { cx: x, cy: y, r: 5, fill: "#087f83" }));
    if (period.length <= 6 || i === 0 || i === period.length - 1)
      svg.append(
        svgTag(
          "text",
          { x, y: y - 10, "text-anchor": "middle", "font-size": 15, fill: "#153751" },
          r.tickets,
        ),
        svgTag(
          "text",
          { x, y: 169, "text-anchor": "middle", "font-size": 13, fill: "#405875" },
          r.name.slice(2),
        ),
      );
    const b = el("button", r.name + " · " + r.tickets);
    b.onclick = () => pick("month", r.name);
    strip.append(b);
  });
  trend.append(svg, strip);
  if (months.length > 12) trend.append(el("small", "Latest 12 opening months shown."));
  const table = el("table"),
    head = table.createTHead().insertRow();
  for (const l of ["Queue", "P1", "P2", "P3"]) head.append(el("th", l));
  const body = table.createTBody();
  let slow = 0;
  for (const g of groups) {
    const line = body.insertRow();
    line.append(el("th", g.name));
    for (const priority of ["P1", "P2", "P3"]) {
      const m = E.metrics(current.filter((t) => t.queue === g.name && t.priority === priority));
      const cell = line.insertCell();
      cell.textContent = m.resolved ? num(m.avg) + " h" : "—";
      cell.className = m.resolved ? (m.avg < 5 ? "low" : m.avg < 12 ? "mid" : "high") : "";
      if (m.resolved) slow = Math.max(slow, m.avg);
    }
  }
  matrix.append(table);
  $("heatnote").textContent = slow
    ? "Darker cells indicate longer average resolution times. Only resolved work is counted."
    : "No positive durations in this selection.";
}
