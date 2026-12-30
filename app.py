from urllib.parse import urlparse

from flask import Flask, jsonify, render_template, request

import db

app = Flask(__name__)
db.init()


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/status")
def status():
    with db.cursor() as cur:
        cur.execute("SELECT id, name, url FROM monitors ORDER BY id")
        monitors = cur.fetchall()

        for monitor in monitors:
            cur.execute(
                "SELECT ok, code, ms FROM checks WHERE monitor_id = %s "
                "ORDER BY id DESC LIMIT 40",
                (monitor["id"],),
            )
            monitor["history"] = cur.fetchall()[::-1]

            cur.execute(
                "SELECT round(100.0 * avg(ok::int), 2)::float AS uptime FROM checks "
                "WHERE monitor_id = %s AND checked_at > now() - interval '1 hour'",
                (monitor["id"],),
            )
            monitor["uptime"] = cur.fetchone()["uptime"]

        cur.execute(
            "SELECT m.name, i.reason, "
            "extract(epoch FROM i.started_at)::float AS started, "
            "extract(epoch FROM i.ended_at)::float AS ended "
            "FROM incidents i JOIN monitors m ON m.id = i.monitor_id "
            "ORDER BY i.id DESC LIMIT 10"
        )
        incidents = cur.fetchall()

    return jsonify(monitors=monitors, incidents=incidents)


@app.post("/api/monitors")
def add_monitor():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()[:40]
    url = str(data.get("url", "")).strip()[:300]

    parts = urlparse(url)
    if not name or parts.scheme not in ("http", "https") or not parts.netloc:
        return jsonify(error="Enter a name and a full address, like https://example.com"), 400

    with db.cursor() as cur:
        cur.execute("INSERT INTO monitors (name, url) VALUES (%s, %s)", (name, url))
    return jsonify(ok=True), 201


@app.delete("/api/monitors/<int:monitor_id>")
def delete_monitor(monitor_id):
    with db.cursor() as cur:
        cur.execute("DELETE FROM monitors WHERE id = %s", (monitor_id,))
    return "", 204


@app.get("/health")
def health():
    with db.cursor() as cur:
        cur.execute("SELECT 1")
    return jsonify(status="ok")
