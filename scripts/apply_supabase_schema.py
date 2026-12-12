"""
Apply supabase/schema.sql to your Supabase project.

This uses the *direct PostgreSQL connection string* (not the REST API),
because PostgREST cannot run DDL. Grab it from your Supabase dashboard:
    Project Settings  ->  Database  ->  Connection string  ->  URI
It looks like:
    postgresql://postgres:<PASSWORD>@db.<project-ref>.supabase.co:5432/postgres

Set it in .env as SUPABASE_DB_URL, then run from the project root:
    python scripts/apply_supabase_schema.py

The schema is idempotent — running it again is safe.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings  # noqa: E402

SCHEMA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "supabase", "schema.sql",
)


def main() -> int:
    url = settings.SUPABASE_DB_URL or os.environ.get("SUPABASE_DB_URL")
    if not url:
        print("ERROR: SUPABASE_DB_URL is not set.\n"
              "Add the Supabase Postgres connection string to .env, e.g.\n"
              "  SUPABASE_DB_URL=postgresql://postgres:<PASSWORD>@db.<ref>.supabase.co:5432/postgres")
        return 1

    try:
        import psycopg2
    except ImportError:
        print("ERROR: psycopg2 is not installed. Run: pip install psycopg2-binary")
        return 1

    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        sql = fh.read()

    print(f"Connecting to Supabase Postgres and applying {os.path.relpath(SCHEMA_PATH)} ...")
    conn = psycopg2.connect(url)
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(sql)
        print("Done. Tables created (or already present).")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
