#!/usr/bin/env python3
import duckdb
import argparse
import time

def now_millis():
    return time.time_ns() // 1_000_000

def run(graph, start, out=None, profile=False):
    conn = duckdb.connect()

    conn.execute(f"ATTACH '{graph}' AS g (READ_ONLY)")

    if profile:
        conn.execute("PRAGMA enable_profiling='json'")

    print(f"Processing starts at: {now_millis()}")

    conn.execute(f"""
        CREATE TABLE d AS SELECT {start} as id, CAST(0 AS DOUBLE) AS dist
    """)

    while True:
        conn.execute("""
            CREATE TABLE d2 AS
            SELECT id, min(dist) AS dist
            FROM (
                SELECT g.e.target AS id, d.dist + e.weight AS dist
                FROM d
                JOIN g.e ON d.id = e.source

                UNION ALL

                SELECT id, dist
                FROM d
            )
            GROUP BY id
        """)

        (diff,) = conn.sql("""
            SELECT count(id) AS numChanged FROM (
                (
                    SELECT id, dist FROM d
                    EXCEPT
                    SELECT id, dist FROM d2
                )
                UNION ALL
                (
                    SELECT id, dist FROM d2
                    EXCEPT
                    SELECT id, dist FROM d
                )
            )
        """).fetchone()

        conn.execute("DROP TABLE d")
        conn.execute("ALTER TABLE d2 RENAME TO d")

        if diff == 0:
            break

    print(f"Processing ends at: {now_millis()}")

    if out:
        conn.execute("""
            CREATE TABLE sssp AS
            SELECT v.id, coalesce(cast(d.dist AS text), 'infinity') AS dist
            FROM g.v
            LEFT JOIN d ON d.id = v.id
        """)

        conn.execute(f"""
            COPY (SELECT * FROM sssp ORDER BY id ASC) TO '{out}' (DELIMITER ' ', HEADER false)
        """)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('graph')
    parser.add_argument('start', type=int)
    parser.add_argument('--out')
    parser.add_argument('--profile', action=argparse.BooleanOptionalAction)

    args = parser.parse_args()
    run(args.graph, args.start, args.out, args.profile)
