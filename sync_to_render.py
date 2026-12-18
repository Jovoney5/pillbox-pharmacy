"""
One-off tool: push ALL local SQLite data up to the Render Postgres database.

Mode: OVERWRITE. Each `leeds_*` table on Render is emptied and replaced with an
exact copy of the same table from the local SQLite file. Render-only rows (e.g.
orders placed on the live site) are discarded — the two DBs end up identical.

Usage
-----
    # paste your Render *External* Database URL (Dashboard → your Postgres →
    # "External Database URL"). It starts with postgres:// or postgresql://.
    export RENDER_DATABASE_URL='postgresql://user:pass@host.oregon-postgres.render.com/dbname'
    python sync_to_render.py

Safe to re-run anytime you want Render to match local again.
"""

import os
import sys
import json
import sqlite3

import psycopg2

# Logical tables the live app uses (prefixed with leeds_ in the DB).
TABLE_PREFIX = "leeds_"
TABLES = [
    "products", "orders", "staff", "appointments", "ads",
    "events", "searches", "invoices", "returns", "prescriptions",
    "users",
]

LOCAL_DB = os.path.join(os.path.dirname(__file__), "pillbox.db")


def _phys(table):
    return TABLE_PREFIX + table


def read_local(table):
    """Return list of (id, data_json_string) from the local SQLite table."""
    phys = _phys(table)
    conn = sqlite3.connect(LOCAL_DB)
    conn.row_factory = sqlite3.Row
    exists = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (phys,)
    ).fetchone()
    if not exists:
        conn.close()
        return []
    rows = conn.execute(
        f'SELECT id, data FROM "{phys}" ORDER BY rowid'
    ).fetchall()
    conn.close()
    return [(r["id"], r["data"]) for r in rows]


def main():
    url = os.environ.get("RENDER_DATABASE_URL", "").strip()
    if not url:
        sys.exit("ERROR: set RENDER_DATABASE_URL to your Render External Database URL first.")

    pg = psycopg2.connect(url)
    pg.autocommit = False
    cur = pg.cursor()

    total = 0
    for table in TABLES:
        phys = _phys(table)
        # Make sure the table exists on Render (matches db.py schema).
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS {phys} ("
            f"  id   TEXT PRIMARY KEY,"
            f"  seq  BIGSERIAL,"
            f"  data JSONB NOT NULL"
            f")"
        )

        local_rows = read_local(table)
        cur.execute(f"DELETE FROM {phys}")
        for rec_id, data in local_rows:
            # data is already a JSON string from SQLite; validate then store.
            obj = json.loads(data)
            cur.execute(
                f"INSERT INTO {phys} (id, data) VALUES (%s, %s)",
                (str(rec_id), json.dumps(obj)),
            )
        print(f"  {table:15} {len(local_rows):4} rows -> Render")
        total += len(local_rows)

    pg.commit()
    cur.close()
    pg.close()
    print(f"\nDone. {total} rows pushed. Render now matches local.")


if __name__ == "__main__":
    main()