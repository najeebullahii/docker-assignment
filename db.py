import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor

SCHEMA = """
CREATE TABLE IF NOT EXISTS monitors (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checks (
    id BIGSERIAL PRIMARY KEY,
    monitor_id INTEGER NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
    ok BOOLEAN NOT NULL,
    code INTEGER,
    ms INTEGER NOT NULL,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS checks_recent ON checks (monitor_id, id DESC);
CREATE TABLE IF NOT EXISTS incidents (
    id SERIAL PRIMARY KEY,
    monitor_id INTEGER NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
    reason TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at TIMESTAMPTZ
);
"""


@contextmanager
def cursor():
    """Open a connection, run the queries, save the changes and close."""
    conn = psycopg2.connect(
        host=os.environ.get("DB_HOST", "database"),
        dbname=os.environ.get("DB_NAME", "pulse"),
        user=os.environ.get("DB_USER", "pulse"),
        password=os.environ["DB_PASSWORD"],
    )
    try:
        with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
    finally:
        conn.close()


def init():
    """Create the tables once, even if several containers start together."""
    with cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(1)")
        cur.execute(SCHEMA)
