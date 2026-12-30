const $ = (id) => document.getElementById(id);

// Build elements with textContent so names typed by users are never run as code.
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function chart(history) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 100 40");
  svg.setAttribute("preserveAspectRatio", "none");

  const max = Math.max(...history.map((c) => c.ms), 1);
  const points = history.map((c, i) => {
    const x = (i / Math.max(history.length - 1, 1)) * 100;
    const y = 38 - (c.ms / max) * 36;
    return `${x},${y}`;
  });

  const line = document.createElementNS(ns, "polyline");
  line.setAttribute("points", points.join(" "));
  svg.append(line);
  return svg;
}

function monitorCard(monitor) {
  const last = monitor.history.at(-1);
  const state = !last ? "" : last.ok ? "up" : "down";
  const card = el("article", `card monitor ${state}`);

  const top = el("div", "row");
  const remove = el("button", "remove", "×");
  remove.title = "Remove monitor";
  remove.onclick = async () => {
    if (!confirm(`Stop monitoring ${monitor.name}?`)) return;
    await fetch(`/api/monitors/${monitor.id}`, { method: "DELETE" });
    refresh();
  };
  top.append(el("h2", "", monitor.name), remove);

  card.append(top, el("div", "url", monitor.url));

  if (!last) {
    card.append(el("p", "muted", "Waiting for the first check"));
    return card;
  }

  card.append(el("div", "big", last.ok ? `${last.ms} ms` : "Down"));
  card.append(chart(monitor.history));

  const beats = el("div", "beats");
  monitor.history.forEach((c) => beats.append(el("i", c.ok ? "" : "fail")));
  card.append(beats);

  const uptime = monitor.uptime === null ? "-" : `${monitor.uptime}%`;
  card.append(el("p", "muted", `Uptime in the last hour: ${uptime}`));
  return card;
}

function incidentRow(incident) {
  const row = el("li");
  const start = new Date(incident.started * 1000).toLocaleString();
  const length = incident.ended
    ? `Recovered after ${Math.round(incident.ended - incident.started)} seconds`
    : "Still down";
  row.append(el("span", "", `${incident.name}: ${incident.reason}`));
  row.append(el("span", "muted", `${start}. ${length}`));
  return row;
}

async function refresh() {
  let data;
  try {
    const response = await fetch("/api/status");
    if (!response.ok) throw new Error();
    data = await response.json();
  } catch {
    $("overall").textContent = "Cannot reach the server";
    $("overall").className = "pill bad";
    return;
  }

  const latest = data.monitors.map((m) => m.history.at(-1)).filter(Boolean);
  const down = latest.filter((c) => !c.ok).length;
  const up = latest.filter((c) => c.ok);

  $("total").textContent = data.monitors.length;
  $("down").textContent = down;
  $("average").textContent = up.length
    ? `${Math.round(up.reduce((sum, c) => sum + c.ms, 0) / up.length)} ms`
    : "-";

  $("overall").textContent = !latest.length
    ? "Waiting for checks"
    : down ? `${down} down` : "All systems up";
  $("overall").className = `pill ${!latest.length ? "" : down ? "bad" : "good"}`;

  $("monitors").replaceChildren(...data.monitors.map(monitorCard));
  $("incidents").replaceChildren(
    ...(data.incidents.length
      ? data.incidents.map(incidentRow)
      : [el("li", "muted", "No incidents so far")])
  );
}

$("add-form").onsubmit = async (event) => {
  event.preventDefault();
  const response = await fetch("/api/monitors", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: $("name").value, url: $("url").value }),
  });
  if (response.ok) {
    event.target.reset();
    $("error").textContent = "";
    refresh();
  } else {
    $("error").textContent = (await response.json()).error;
  }
};

refresh();
setInterval(refresh, 5000);
