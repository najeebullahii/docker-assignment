import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import db

INTERVAL = int(os.environ.get("CHECK_INTERVAL", "10"))
FAILS_BEFORE_INCIDENT = 2


def check(url):
    """Visit a website and report if it answered, its status code and the time taken."""
    start = time.monotonic()
    code = None
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Pulse/1.0"})
        with urllib.request.urlopen(request, timeout=5) as response:
            code = response.status
    except urllib.error.HTTPError as error:
        code = error.code
    except Exception:
        pass
    ms = int((time.monotonic() - start) * 1000)
    ok = code is not None and code < 400
    return ok, code, ms


def record(monitor_id, ok, code, ms):
    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM monitors WHERE id = %s FOR SHARE", (monitor_id,))
        if not cur.fetchone():
            return  # deleted while we were checking it

        cur.execute(
            "INSERT INTO checks (monitor_id, ok, code, ms) VALUES (%s, %s, %s, %s)",
            (monitor_id, ok, code, ms),
        )

        if ok:
            cur.execute(
                "UPDATE incidents SET ended_at = now() "
                "WHERE monitor_id = %s AND ended_at IS NULL",
                (monitor_id,),
            )
            return

        cur.execute(
            "SELECT ok FROM checks WHERE monitor_id = %s ORDER BY id DESC LIMIT %s",
            (monitor_id, FAILS_BEFORE_INCIDENT),
        )
        recent = cur.fetchall()
        down = len(recent) == FAILS_BEFORE_INCIDENT and not any(r["ok"] for r in recent)
        if down:
            reason = f"HTTP {code}" if code else "No response"
            cur.execute(
                "INSERT INTO incidents (monitor_id, reason) SELECT %s, %s "
                "WHERE NOT EXISTS (SELECT 1 FROM incidents "
                "WHERE monitor_id = %s AND ended_at IS NULL)",
                (monitor_id, reason, monitor_id),
            )


def run_once(pool):
    with db.cursor() as cur:
        cur.execute("SELECT id, url FROM monitors")
        monitors = cur.fetchall()

    results = pool.map(check, [m["url"] for m in monitors])
    for monitor, result in zip(monitors, results):
        record(monitor["id"], *result)
        print(f"{monitor['url']} ok={result[0]} code={result[1]} {result[2]}ms", flush=True)

    with db.cursor() as cur:
        cur.execute("DELETE FROM checks WHERE checked_at < now() - interval '24 hours'")


def main():
    db.init()
    print(f"Checker started, checking every {INTERVAL} seconds", flush=True)
    with ThreadPoolExecutor(max_workers=10) as pool:
        while True:
            try:
                run_once(pool)
            except Exception as error:
                print(f"Check round failed: {error}", flush=True)
            time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
